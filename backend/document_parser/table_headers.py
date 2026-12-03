"""Column header detection shared by the DOCX and PDF readers."""


def set_column_headers(columns, rows, merged, *, marked_rows=(), bold_rows=(),
                       external_names=(), pdf_first_row=False):
    """Set available labels and return whether the header is ambiguous."""
    count = len(columns)
    horizontal_spans = {(m['row_id'], m['col_id']): m['colspan'] for m in merged if m['colspan'] > 1}

    def labels_in(row):
        return {c['col_id']: c['text_raw'].strip() for c in row['cells'] if c['text_raw'].strip()}

    def starts_with_number(value):
        return value.lstrip('−-+')[:1].isdigit()

    def use(labels):
        for column in columns:
            column['header'] = labels.get(column['col_id'])

    for index, row in enumerate(rows):
        labels = labels_in(row)
        if labels and not (count > 1 and len(labels) == 1 and any(
            horizontal_spans.get((row['row_id'], cid)) == count for cid in labels
        )):
            break
    else:
        return False

    for marked in rows[index:]:
        if marked['row_id'] in marked_rows:
            marked_labels = {cid: value for cid, value in labels_in(marked).items()
                             if (marked['row_id'], cid) not in horizontal_spans}
            if marked_labels:
                use(marked_labels)
                return False

    full_text_row = len(labels) == count and all(
        not starts_with_number(value) and any(c.isalpha() for c in value) for value in labels.values()
    )
    next_row = rows[index + 1] if index + 1 < len(rows) else None
    data_follows = next_row and any(
        '\n' in value or starts_with_number(value) for value in labels_in(next_row).values()
    )
    bold_header = row['row_id'] in bold_rows and (not next_row or next_row['row_id'] not in bold_rows)
    if full_text_row and (bold_header or (count > 1 and data_follows)):
        use(labels)
        return False

    if len(external_names) == count and all(name and name.strip() for name in external_names):
        use({column['col_id']: name.strip() for column, name in zip(columns, external_names)})
        return False

    if full_text_row and index == 0 and pdf_first_row:
        use(labels)
    return full_text_row and count > 1
