"""DOCX reader: top-level body paragraphs and tables in XML order."""
from __future__ import annotations
from datetime import timezone
from io import BytesIO
import re
from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from .table_headers import set_column_headers


def _get(element, tag):
    return element.find(qn(tag)) if element is not None else None


def _val(element, tag, default=None):
    item = _get(element, tag)
    return item.get(qn('w:val'), default) if item is not None else default


def _on(element):
    return element is not None and element.get(qn('w:val')) not in ('0', 'false', 'off')


def _date(value):
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat().replace('+00:00', 'Z')


def _warning(warnings, code, message, partial=False):
    if not any(w['code'] == code for w in warnings):
        warnings.append({'code': code, 'message': message, 'node_id': None,
                         'severity': 'warning', 'affects_completeness': partial})


class Numbering:
    """Best-effort reconstruction of common decimal Word lists."""
    def __init__(self, doc, warnings):
        self.warnings = warnings
        self.counters = {}
        try:
            self.root = doc.part.numbering_part.element
        except (KeyError, NotImplementedError):
            self.root = None

    def apply(self, p):
        numpr = _get(p._p.pPr, 'w:numPr')
        style = p.style
        while numpr is None and style is not None:
            numpr = _get(_get(style.element, 'w:pPr'), 'w:numPr')
            style = style.base_style
        if numpr is None:
            return p.text, False
        num_id = _val(numpr, 'w:numId')
        if num_id in (None, '0'):
            return p.text, False
        ilvl = int(_val(numpr, 'w:ilvl', '0'))
        try:
            num = next(n for n in self.root.findall(qn('w:num')) if n.get(qn('w:numId')) == num_id)
            aid = _val(num, 'w:abstractNumId')
            abstract = next(n for n in self.root.findall(qn('w:abstractNum')) if n.get(qn('w:abstractNumId')) == aid)
            def level(i):
                override = next((o for o in num.findall(qn('w:lvlOverride')) if o.get(qn('w:ilvl')) == str(i)), None)
                base = _get(override, 'w:lvl')
                if base is None:
                    base = next(n for n in abstract.findall(qn('w:lvl')) if n.get(qn('w:ilvl')) == str(i))
                start = int(_val(override, 'w:startOverride', _val(base, 'w:start', '1')))
                return base, start
            lvl, start = level(ilvl)
            fmt = _val(lvl, 'w:numFmt')
            pattern = _val(lvl, 'w:lvlText', '')
            state = self.counters.setdefault(num_id, {})
            if _get(lvl, 'w:lvlRestart') is not None:
                _warning(self.warnings, 'DOCX_LIST_RESTART', 'Нестандартные правила перезапуска нумерации могут быть восстановлены неточно.', True)
            state[ilvl] = state.get(ilvl, start - 1) + 1
            for i in list(state):
                if i > ilvl:
                    del state[i]
            if fmt == 'bullet':
                return p.text, True
            if fmt != 'decimal' or not pattern:
                raise ValueError('unsupported numbering')
            def replace(m):
                i = int(m.group(1)) - 1
                referenced, first = level(i)
                if _val(referenced, 'w:numFmt') != 'decimal':
                    raise ValueError('mixed numbering')
                return str(state.get(i, first))
            prefix = re.sub(r'%([1-9])', replace, pattern)
            return f'{prefix} {p.text}'.rstrip(), True
        except (AttributeError, StopIteration, ValueError, TypeError):
            _warning(self.warnings, 'DOCX_NUMBERING_UNSUPPORTED', 'Часть автоматической нумерации Word не удалось восстановить.', True)
            return p.text, True


def _style_chain(style):
    properties = []
    seen = set()
    while style is not None and style.style_id not in seen:
        seen.add(style.style_id)
        rpr = _get(style.element, 'w:rPr')
        if rpr is not None:
            properties.append(rpr)
        style = style.base_style
    return properties[::-1]


class RunStyles:
    """Resolve the run properties represented in the output schema."""

    def __init__(self, doc):
        defaults = _get(doc.styles.element, 'w:docDefaults')
        self.defaults = _get(_get(defaults, 'w:rPrDefault'), 'w:rPr')
        self.theme_fonts = {}
        self.chains = {}
        try:
            theme = parse_xml(doc.part.part_related_by(RT.THEME).blob)
        except KeyError:
            return
        scheme = _get(_get(theme, 'a:themeElements'), 'a:fontScheme')
        for name in ('major', 'minor'):
            latin = _get(_get(scheme, f'a:{name}Font'), 'a:latin')
            if latin is not None and latin.get('typeface'):
                self.theme_fonts[f'{name}Ascii'] = latin.get('typeface')
                self.theme_fonts[f'{name}HAnsi'] = latin.get('typeface')

    def _chain(self, style):
        if style is None:
            return []
        if style.style_id not in self.chains:
            self.chains[style.style_id] = _style_chain(style)
        return self.chains[style.style_id]

    def _effective(self, inherited, direct):
        fonts = {'ascii': None, 'hAnsi': None}
        size = None
        toggles = {tag: _on(_get(self.defaults, tag)) for tag in ('w:b', 'w:i')}
        for rpr in (self.defaults, *inherited, direct):
            rfonts = _get(rpr, 'w:rFonts')
            if rfonts is not None:
                for slot in fonts:
                    theme = self.theme_fonts.get(rfonts.get(qn(f'w:{slot}Theme')))
                    fonts[slot] = theme or rfonts.get(qn(f'w:{slot}')) or fonts[slot]
            value = _val(rpr, 'w:sz')
            if value is not None and value.isdecimal():
                size = int(value) / 2
        for tag in toggles:
            for rpr in inherited:
                if _on(_get(rpr, tag)):
                    toggles[tag] = not toggles[tag]
            value = _get(direct, tag)
            if value is not None:
                toggles[tag] = _on(value)
        return fonts, size, toggles['w:b'], toggles['w:i']

    def paragraph(self, p):
        paragraph_chain = self._chain(p.style)
        styles = []
        for item in p.iter_inner_content():
            for run in [item] if isinstance(item, Run) else item.runs:
                if not run.text.strip():
                    continue
                fonts, size, bold, italic = self._effective(paragraph_chain + self._chain(run.style), run._r.rPr)
                slot = 'hAnsi' if any(c.isalpha() and not c.isascii() for c in run.text) else 'ascii'
                styles.append((fonts[slot] or fonts['ascii'] or fonts['hAnsi'], size, bold, italic))
        keys = ('font', 'size_pt', 'bold', 'italic')
        if not styles:
            return dict.fromkeys(keys)
        return {key: values[0] if all(v == values[0] for v in values) else None
                for key, values in zip(keys, zip(*styles))}


def _heading(p):
    style = p.style
    if style and style.style_id.lower() == 'title':
        return 'title', None
    outline = _val(p._p.pPr, 'w:outlineLvl')
    while outline is None and style is not None:
        outline = _val(_get(style.element, 'w:pPr'), 'w:outlineLvl')
        if outline is None:
            m = re.fullmatch(r'Heading([1-9])', style.style_id, re.IGNORECASE)
            if m:
                return 'paragraph', int(m.group(1))
        style = style.base_style
    return 'paragraph', int(outline) + 1 if outline is not None and 0 <= int(outline) <= 8 else None


def _table(table, warnings, styles):
    from .parser import normalize
    n = len(table.columns)
    columns = [{'col_id': f'c{i+1}', 'header': None,
                'width': col.width.pt if col.width is not None else None}
               for i, col in enumerate(table.columns)]
    rows = []
    active = {}
    marked_rows, bold_rows = set(), set()
    for i, row in enumerate(table.rows):
        rid = f'r{i+1}'
        cells = []
        cell_bold = []
        next_active = {}
        pos = row.grid_cols_before
        for tc in row._tr.tc_lst:
            span = tc.grid_span
            vm = tc.vMerge
            if vm == 'continue' and pos in active:
                cell = active[pos]
                cell['rowspan'] += 1
                next_active[pos] = cell
            else:
                obj = _Cell(tc, table)
                if obj.tables:
                    _warning(warnings, 'DOCX_NESTED_TABLE', 'Вложенная таблица не извлечена как самостоятельная структура.', True)
                text = obj.text
                cell_bold.extend(styles.paragraph(p)['bold'] for p in obj.paragraphs if p.text.strip())
                cell = {'col_id': f'c{pos+1}', 'text_raw': text, 'text_normalized': normalize(text), 'rowspan': 1, 'colspan': span}
                cells.append(cell)
                if vm == 'restart':
                    next_active[pos] = cell
            pos += span
        active = next_active
        rows.append({'row_id': rid, 'cells': cells})
        if _on(_get(row._tr.trPr, 'w:tblHeader')):
            marked_rows.add(rid)
        if cell_bold and all(cell_bold):
            bold_rows.add(rid)
    merged = [{'row_id': row['row_id'], 'col_id': c['col_id'], 'rowspan': c['rowspan'], 'colspan': c['colspan']}
              for row in rows for c in row['cells'] if c['rowspan'] > 1 or c['colspan'] > 1]
    header_ambiguous = set_column_headers(columns, rows, merged, marked_rows=marked_rows, bold_rows=bold_rows)
    lines = []
    for row in rows:
        grid = [''] * n
        for c in row['cells']:
            idx = int(c['col_id'][1:]) - 1
            if idx < n:
                grid[idx] = c['text_raw']
        lines.append('\t'.join(grid))
    for row in rows:
        for cell in row['cells']:
            cell.pop('rowspan')
            cell.pop('colspan')
    return {'kind': 'table', 'text': '\n'.join(lines), 'header_ambiguous': header_ambiguous,
            'table': {'columns': columns, 'rows': rows, 'merged_cells': merged}}


def read_docx(data, warnings):
    doc = Document(BytesIO(data))
    blocks = []
    numbering = Numbering(doc, warnings)
    styles = RunStyles(doc)
    for element in doc.element.body:
        if element.tag == qn('w:p'):
            p = Paragraph(element, doc)
            text, is_list = numbering.apply(p)
            kind, level = _heading(p)
            blocks.append({'kind': kind, 'text': text, 'heading_level': level, 'is_list': is_list,
                           'style': styles.paragraph(p)})
        elif element.tag == qn('w:tbl'):
            blocks.append(_table(Table(element, doc), warnings, styles))
        elif element.tag != qn('w:sectPr'):
            _warning(warnings, 'DOCX_UNSUPPORTED_BLOCK', 'Некоторые специальные элементы DOCX пропущены.', True)
    for tag in ('w:txbxContent', 'w:ins', 'w:del', 'w:footnoteReference', 'w:endnoteReference', 'w:drawing'):
        if any(True for _ in doc.element.body.iter(qn(tag))):
            _warning(warnings, 'DOCX_SPECIAL_CONTENT', 'Рисунки, текстовые поля, сноски или правки Word могут быть не извлечены полностью.', True)
            break
    if any(any(p.text.strip() for p in hf.paragraphs) or hf.tables
           for s in doc.sections for hf in (s.header, s.footer)):
        _warning(warnings, 'DOCX_HEADERS_FOOTERS', 'Колонтитулы не включены в основной текст.', True)
    core = doc.core_properties
    return blocks, {'title': core.title or None, 'author': core.author or None, 'created_at': _date(core.created),
                    'modified_at': _date(core.modified), 'page_count': None}
