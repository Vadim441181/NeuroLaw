"""Public parser interface and format-independent document assembly."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .docx_parser import read_docx
from .pdf_parser import read_pdf

VERSION = '0.1.2'
NUMBER = re.compile(r'^\s*(\d+(?:\.\d+)*)(?:[.)])?(?=\s|$)\s*')
REFERENCE = re.compile(
    r'(?<!\w)(?P<kind>п\.\s*п\.|пп\.|п\.|(?:под)?пункт(?:ами|ах|ам|ов|ом|у|а|е|ы)?'
    r'|раздел(?:ами|ах|ам|ов|ом|у|а|е|ы)?|приложени(?:ями|ях|ям|ем|[еяюий])'
    r'|ст\.|стать(?:ями|ях|ям|ей|ею|[яиею])|статей|таблиц(?:ами|ах|ам|ей|ею|[аеуы])?)'
    r'\s*(?:№\s*)?(?P<label>\d+(?:\.\d+)*)(?!\w|\.\d)', re.IGNORECASE,
)
CAPTION = re.compile(r'^\s*Таблица(?:\s*№\s*|\s+)\d+\b', re.IGNORECASE)
APPENDIX = re.compile(r'^\s*Приложение(?:\s*№\s*|\s+)\d+(?:\.\d+)*(?!\w|\.\d)', re.IGNORECASE)
HEADING_LABELS = {'пункт', 'подпункт', 'раздел', 'статья', 'приложение', 'таблица'}


class DocumentParseError(Exception):
    """Fatal error. The caller can log code and report without saving a partial document."""
    def __init__(self, code: str, message: str, report: dict | None = None):
        super().__init__(message)
        self.code = code
        self.report = report


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def normalize(text: str) -> str:
    # Preserve the original in text_raw; normalize as in the agreed example.
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', text)).strip().lower().replace('ё', 'е')


def number_parts(text: str) -> tuple[str | None, str | None]:
    m = NUMBER.match(text)
    if not m:
        return None, None
    label = m.group(1)
    if '.' not in label and m.group(0).strip() == label:
        return None, None
    # Do not treat a typical date at the beginning of a paragraph as a clause.
    if re.fullmatch(r'\d{1,2}\.\d{1,2}\.\d{4}', label):
        return None, None
    return label, m.group(0).strip()


def appendix_heading(text: str, styled_heading: bool = False) -> bool:
    match = APPENDIX.match(text)
    if not match:
        return False
    suffix = text[match.end():]
    return (styled_heading or not suffix.strip() or suffix.lstrip(' \t\u00a0').startswith('\n')
            or suffix.lstrip().startswith(('.', ':', '—', '–', '-')))


def detect_language(text: str) -> str | None:
    # Heuristic for the Russian/English contracts in this project, not general language identification.
    cyr = len(re.findall(r'[А-Яа-яЁё]', text))
    lat = len(re.findall(r'[A-Za-z]', text))
    if cyr + lat < 10:
        return None
    return 'ru' if cyr > lat * 2 else 'en' if lat > cyr * 2 else None


def parse_document(file_path: str | Path, *, document_id: str | None = None,
                   version_id: str | None = None, version_number: int = 1,
                   previous_version_id: str | None = None, source_type: str = 'upload',
                   external_id: str | None = None, received_at: str | None = None) -> dict:
    """Read a local PDF/DOCX and return a JSON-serializable dictionary."""
    path = Path(file_path)
    ext = path.suffix.lower()
    started = now()
    warnings: list[dict] = []
    report: dict[str, Any] = {
        'parser': {'name': f'{ext.lstrip(".") or "unknown"}-parser', 'version': VERSION},
        'status': 'ok', 'started_at': started, 'finished_at': None,
        'warnings': warnings, 'errors': [], 'stats': {'nodes_total': 0, 'tables_total': 0, 'references_total': 0, 'chars_total': 0},
    }

    def fail(code: str, message: str) -> None:
        report['status'] = 'error'
        for warning in warnings:
            warning.pop('affects_completeness', None)
        report['finished_at'] = now()
        report['errors'].append({'code': code, 'message': message, 'node_id': None, 'severity': 'error'})
        raise DocumentParseError(code, message, report)

    if ext not in ('.pdf', '.docx'):
        fail('UNSUPPORTED_FORMAT', 'Поддерживаются только PDF и DOCX.')
    if not path.is_file():
        fail('FILE_NOT_FOUND', 'Файл не найден.')
    if version_number < 1:
        fail('INVALID_VERSION', 'Номер версии должен быть положительным.')
    try:
        data = path.read_bytes()
        blocks, metadata = (read_docx if ext == '.docx' else read_pdf)(data, warnings)
    except Exception as exc:
        fail('READ_FAILED', f'Не удалось обработать документ: {exc}')

    nodes: list[dict] = []
    tables: list[dict] = []
    references: list[dict] = []
    parts: list[str] = []
    cursor = 0
    title = metadata.pop('title', None) or None
    numbered: dict[str, list[dict]] = {}
    stack: list[dict] = []

    def new_node(block: dict, kind: str, parent: dict | None, level: int,
                 label: str | None = None, raw_number: str | None = None) -> dict:
        nonlocal cursor
        text = block['text']
        if kind != 'document' and text:
            if parts:
                parts.append('\n')
                cursor += 1
            start = cursor
            parts.append(text)
            cursor += len(text)
            end = cursor
        elif kind == 'document':
            start = end = None
        else:
            start = end = cursor
        node_id = f'node-{len(nodes)}'
        node = {
            'node_id': node_id, 'parent_id': parent['node_id'] if parent else None,
            'children_ids': [], 'type': kind, 'level': level,
            'numbering': {'label': label, 'scheme': 'decimal' if label else None, 'raw': raw_number},
            'title': text if kind in ('heading', 'title') else None,
            'text_raw': text, 'text_normalized': normalize(text[NUMBER.match(text).end():] if label and NUMBER.match(text) else text),
            'char_start': start, 'char_end': end,
            'page_start': block.get('page'), 'page_end': block.get('page'),
            'style': block.get('style') or {'font': None, 'size_pt': None, 'bold': None, 'italic': None},
            'flags': {'is_heading': kind in ('heading', 'title'), 'is_list': bool(block.get('is_list')), 'is_table_ref': kind == 'table'},
        }
        nodes.append(node)
        if parent is not None:
            parent['children_ids'].append(node_id)
        return node

    root = new_node({'text': ''}, 'document', None, 0)
    stack.append(root)
    previous_block: dict | None = None
    appendix = None
    last_main_number = None
    last_appendix_number = None

    def warn_node(code: str, message: str, node_id: str) -> None:
        warnings.append({'code': code, 'message': message, 'node_id': node_id, 'severity': 'warning'})

    for block in blocks:
        text = block['text']
        if not text.strip() and block['kind'] != 'table':
            continue
        label, raw_number = number_parts(text)
        heading_level = block.get('heading_level')
        is_title = block['kind'] == 'title'
        is_appendix = block['kind'] == 'paragraph' and appendix_heading(text, bool(heading_level))
        ambiguous_boundary = False
        if block['kind'] == 'table':
            node = new_node(block, 'table', stack[-1], stack[-1]['level'] + 1)
            table = block['table']
            table.update({'table_id': f'table-{len(tables) + 1}', 'node_id': node['node_id'],
                          'caption': previous_block['text'] if previous_block and CAPTION.match(previous_block['text']) else None,
                          'char_start': node['char_start'], 'char_end': node['char_end']})
            tables.append({key: table[key] for key in ('table_id', 'node_id', 'caption', 'char_start', 'char_end', 'columns', 'rows', 'merged_cells')})
            if block.get('header_ambiguous'):
                warn_node('AMBIGUOUS_TABLE_HEADER', 'Не удалось уверенно определить заголовки столбцов таблицы.', node['node_id'])
        elif is_title:
            node = new_node(block, 'title', root, 1)
            title = title or text
        elif is_appendix:
            node = new_node(block, 'heading', root, 1)
            appendix = node
            last_appendix_number = None
            stack = [root, appendix]
        elif label or heading_level:
            depth = len(label.split('.')) if label else max(1, heading_level)
            if label and depth == 1:
                number = int(label)
                if appendix and last_main_number is not None and number == last_main_number + 1:
                    if not heading_level or (last_appendix_number is not None and number == last_appendix_number + 1):
                        ambiguous_boundary = True
                    else:
                        appendix = None
                        stack = [root]
                if appendix:
                    last_appendix_number = number
                else:
                    last_main_number = number
            if appendix and (label or depth == 1):
                depth += 1
            # Keep the most recent matching numbered ancestor in the active branch.
            parent = None
            if label and '.' in label:
                prefix = label.rsplit('.', 1)[0]
                parent = next((n for n in reversed(stack) if n['numbering']['label'] == prefix), None)
                if parent is None:
                    warn_node('MISSING_PARENT_NUMBER', f'Не найден активный родитель пункта {label}.', f'node-{len(nodes)}')
            if parent is not None:
                stack = stack[:stack.index(parent) + 1]
            else:
                while len(stack) > 1 and stack[-1]['level'] >= depth:
                    stack.pop()
                parent = stack[-1]
            kind = 'heading' if heading_level else 'clause'
            node = new_node(block, kind, parent, depth, label, raw_number)
            stack.append(node)
            if label:
                numbered.setdefault(label, []).append(node)
        else:
            kind = 'list_item' if block.get('is_list') else 'paragraph'
            node = new_node(block, kind, stack[-1], stack[-1]['level'] + 1)
            # Fallback title only from the first non-empty paragraph, not a clause/table.
            if len(nodes) == 2 and not title and len(text) <= 160:
                title = text
        if block.get('heading_ambiguous'):
            warn_node('PDF_AMBIGUOUS_HEADING', 'По оформлению блока PDF нельзя уверенно отличить заголовок от пункта.', node['node_id'])
        if ambiguous_boundary:
            warn_node('AMBIGUOUS_APPENDIX_BOUNDARY', 'Номер может продолжать и приложение, и основной текст. Блок оставлен в приложении.', node['node_id'])
        previous_block = block
        if node['char_start'] is None:
            continue
        for m in REFERENCE.finditer(text):
            kind_word = m.group('kind').lower()
            if not text[:m.start()].strip() and (
                CAPTION.match(text) or (node['flags']['is_heading'] and kind_word in HEADING_LABELS)
            ):
                continue  # The leading label defines this object; later mentions can be references.
            target_type = ('section' if kind_word.startswith('раздел') else
                           'appendix' if kind_word.startswith('приложени') else
                           'article' if kind_word.startswith(('ст.', 'стать')) else
                           'table' if kind_word.startswith('таблиц') else 'clause')
            references.append({'ref_id': f'ref-{len(references)+1}', 'source_node_id': node['node_id'],
                               'raw_text': m.group(0), 'target_label': m.group('label'),
                               'target_type_hint': target_type,
                               'char_start': node['char_start'] + m.start(),
                               'char_end': node['char_start'] + m.end(),
                               'context_before': text[max(0, m.start()-60):m.start()],
                               'context_after': text[m.end():m.end()+60]})

    full_text = ''.join(parts)
    # Root is a structural container, not a second copy of the complete text.
    title = title or path.stem
    root['title'] = title
    for label, duplicates in numbered.items():
        if len(duplicates) > 1:
            warnings.append({'code': 'DUPLICATE_NUMBER', 'message': f'Повтор номера {label}; сопоставление ссылок может быть неоднозначным.', 'node_id': duplicates[1]['node_id'], 'severity': 'warning'})
    if not full_text.strip():
        warnings.append({'code': 'EMPTY_TEXT', 'message': 'Не извлечено текстовое содержимое.', 'node_id': None, 'severity': 'warning'})
    if any(w.get('affects_completeness') for w in warnings) or not full_text.strip():
        report['status'] = 'partial'
    # Internal completeness flags must not leak into the public JSON.
    for warning in warnings:
        warning.pop('affects_completeness', None)
    report['finished_at'] = now()
    report['stats'] = {'nodes_total': len(nodes), 'tables_total': len(tables),
                       'references_total': len(references), 'chars_total': len(full_text)}
    return {
        'schema_version': '1.0',
        'document': {'document_id': document_id, 'version_id': version_id,
                     'version_number': version_number, 'previous_version_id': previous_version_id,
                     'title': title,
                     'source': {'type': source_type, 'file_name': path.name,
                                'mime_type': 'application/pdf' if ext == '.pdf' else 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                                'file_hash_sha256': hashlib.sha256(data).hexdigest(),
                                'external_id': external_id, 'received_at': received_at},
                     'language': detect_language(full_text), 'metadata': metadata},
        'structure': {'root_id': root['node_id'], 'nodes': nodes},
        'tables': tables, 'references': references, 'parse_report': report,
    }
