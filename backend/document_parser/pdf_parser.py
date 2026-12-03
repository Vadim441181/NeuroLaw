"""PDF reader for text-based documents; table and reading order are heuristic."""
from __future__ import annotations
from collections import Counter
import re
from datetime import datetime
import pymupdf

from .table_headers import set_column_headers


def _date(value):
    if not value:
        return None
    # PDF date: D:YYYYMMDDHHmmSS+HH'mm' (partial dates also exist).
    m = re.fullmatch(r"(?:D:)?(\d{14})(Z|[+-]\d{2}'?\d{2}'?)?", value)
    if not m:
        return None
    zone = m.group(2)
    try:
        d = datetime.strptime(m.group(1), '%Y%m%d%H%M%S')
        if not zone:
            return None
        if zone == 'Z':
            zone = '+0000'
        d = datetime.strptime(m.group(1) + zone.replace("'", ''), '%Y%m%d%H%M%S%z')
        return d.isoformat().replace('+00:00', 'Z')
    except ValueError:
        return None


def _inside(rect, table):
    return table.contains(pymupdf.Point((rect.x0+rect.x1)/2, (rect.y0+rect.y1)/2))


def _table_block(table, page, spans):
    from .parser import CAPTION, normalize
    extracted = table.extract()
    count = table.col_count
    header = table.header
    names = (header.names or []) if header and header.external else []
    if any(name and CAPTION.match(name) for name in names):
        names = []
    columns = [{'col_id': f'c{i+1}', 'header': None, 'width': None} for i in range(count)]
    rows, merged, lines = [], [], []
    bold_rows = set()
    # Estimate spanning cells from the detected grid boundaries.
    geometry = table.rows
    xs = sorted({round(float(c[0]), 3) for c in table.cells} | {round(float(table.bbox[2]), 3)})
    ys = sorted({round(float(r.bbox[1]), 3) for r in geometry} | {round(float(table.bbox[3]), 3)})
    table_rect = pymupdf.Rect(table.bbox)
    table_spans = [(rect, bold) for rect, bold in spans if _inside(rect, table_rect)]
    for i, values in enumerate(extracted):
        rid = f'r{i+1}'
        cells = []
        grid = [''] * count
        for j, text in enumerate(values):
            if text is None:
                continue
            bounds = geometry[i].cells[j]
            rowspan = colspan = 1
            if bounds:
                x0,y0,x1,y1 = bounds
                colspan = max(1, sum(x0-0.01 <= x < x1-0.01 for x in xs))
                rowspan = max(1, sum(y0-0.01 <= y < y1-0.01 for y in ys))
            cell = {'col_id': f'c{j+1}', 'text_raw': text, 'text_normalized': normalize(text)}
            cells.append(cell)
            if j < count:
                grid[j] = text
            if rowspan > 1 or colspan > 1:
                merged.append({'row_id': rid, 'col_id': cell['col_id'], 'rowspan': rowspan, 'colspan': colspan})
        rows.append({'row_id': rid, 'cells': cells})
        lines.append('\t'.join(grid))
        row_rect = pymupdf.Rect(geometry[i].bbox)
        weights = [bold for rect, bold in table_spans if _inside(rect, row_rect)]
        if weights and all(weights):
            bold_rows.add(rid)
    header_ambiguous = set_column_headers(columns, rows, merged, bold_rows=bold_rows, external_names=names,
                                          pdf_first_row=bool(header and not header.external))
    return {'kind': 'table', 'text': '\n'.join(lines), 'page': page, 'header_ambiguous': header_ambiguous,
            'locations': [{'page': page, 'bbox': list(table.bbox)}],
            'table': {'columns': columns, 'rows': rows, 'merged_cells': merged}}


def _line_style(spans):
    def common(values):
        return values[0] if values and all(v == values[0] for v in values) else None
    return {'font': common([s['font'] for s in spans]), 'size_pt': common([round(s['size'], 2) for s in spans]),
            'bold': common([bool(s['flags'] & pymupdf.TEXT_FONT_BOLD) for s in spans]),
            'italic': common([bool(s['flags'] & pymupdf.TEXT_FONT_ITALIC) for s in spans])}


def _mark_headings(blocks):
    from .parser import NUMBER, appendix_heading
    sizes = Counter()
    for block in blocks:
        size = (block.get('style') or {}).get('size_pt')
        if size is not None:
            sizes[size] += len(block['text'])
    body_size = sizes.most_common(1)[0][0] if sizes else None

    next_label = None
    for block in reversed(blocks):
        if block['kind'] == 'table':
            continue
        text = block['text']
        if appendix_heading(text):
            block['heading_level'] = 1
            next_label = None
            continue

        label = block.get('number_label')
        summary = text[NUMBER.match(text).end():] if label else text
        compact = 0 < len(summary) <= 120 and summary.count('\n') <= 1
        title_like = compact and not summary.endswith(('.', '!', '?', ';'))
        style = block.get('style') or {}
        size = style.get('size_pt')
        enlarged = size is not None and body_size is not None and size >= max(body_size + 1, body_size * 1.1)
        bold = style.get('bold') is True
        if label:
            depth = label.count('.') + 1
            has_children = next_label is not None and next_label.startswith(label + '.')
            if title_like and (has_children or (depth == 1 and (bold or enlarged))):
                block['heading_level'] = depth
            elif compact and (bold or enlarged) and (has_children or title_like):
                block['heading_ambiguous'] = True
            next_label = label
        elif title_like and enlarged and bold:
            block['heading_level'] = 1
            next_label = None


def read_pdf(data, warnings):
    from .parser import appendix_heading, number_parts
    output = []
    with pymupdf.open(stream=data, filetype='pdf') as doc:
        if doc.needs_pass:
            raise ValueError('PDF защищён паролем')
        metadata = doc.metadata or {}
        for page in doc:
            pnum = page.number + 1
            items = []
            rects = []
            page_blocks = [block for block in page.get_text('dict', flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)['blocks']
                           if block['type'] == 0]
            page_spans = [(pymupdf.Rect(s['bbox']), bool(s['flags'] & pymupdf.TEXT_FONT_BOLD))
                          for block in page_blocks for line in block['lines'] for s in line['spans'] if s['text'].strip()]
            try:
                for table in page.find_tables().tables:
                    item = _table_block(table, pnum, page_spans)
                    rect = pymupdf.Rect(table.bbox)
                    rects.append(rect)
                    items.append((rect.y0, rect.x0, item))
            except Exception as exc:
                warnings.append({'code': 'PDF_TABLE_DETECTION_FAILED', 'message': f'Страница {pnum}: таблицы не извлечены полностью: {exc}', 'node_id': None, 'severity': 'warning', 'affects_completeness': True})
            has_text = bool(items)
            for block in page_blocks:
                lines = []
                def flush():
                    if not lines:
                        return
                    text = '\n'.join(t for t, _, _ in lines)
                    locs = [{'page': pnum, 'bbox': list(r)} for _, r, _ in lines]
                    styles = [s for _, _, s in lines]
                    style = styles[0] if all(s == styles[0] for s in styles) else None
                    y = min(r.y0 for _, r, _ in lines)
                    x = min(r.x0 for _, r, _ in lines)
                    items.append((y, x, {'kind': 'paragraph', 'text': text, 'page': pnum, 'locations': locs,
                                         'style': style, 'number_label': number_parts(text)[0]}))
                    lines.clear()
                for line in block['lines']:
                    spans = [s for s in line['spans'] if not any(_inside(pymupdf.Rect(s['bbox']), t) for t in rects)]
                    if not spans:
                        flush()
                        continue
                    text = ''.join(s['text'] for s in spans).strip()
                    if not text:
                        continue
                    has_text = True
                    style = _line_style([s for s in spans if s['text'].strip()])
                    if number_parts(text)[0] or appendix_heading(text):
                        flush()
                    elif lines and (number_parts(lines[0][0])[0] or appendix_heading(lines[0][0])):
                        previous = lines[-1][2]
                        size, previous_size = style['size_pt'], previous['size_pt']
                        if ((previous['bold'] is True and style['bold'] is False)
                                or (size is not None and previous_size is not None and previous_size >= size + 1)):
                            flush()
                    lines.append((text, pymupdf.Rect(line['bbox']), style))
                flush()
            if not has_text:
                warnings.append({'code': 'PDF_PAGE_WITHOUT_TEXT', 'message': f'Страница {pnum}: отсутствует извлекаемый текст; возможно, требуется OCR.', 'node_id': None, 'severity': 'warning', 'affects_completeness': True})
            output.extend(item for _, _, item in sorted(items, key=lambda a: (round(a[0], 1), a[1])))
        _mark_headings(output)
        return output, {'title': metadata.get('title') or None, 'author': metadata.get('author') or None,
                        'created_at': _date(metadata.get('creationDate')), 'modified_at': _date(metadata.get('modDate')), 'page_count': len(doc)}
