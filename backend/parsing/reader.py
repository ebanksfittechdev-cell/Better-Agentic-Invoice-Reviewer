"""Steps 4–5: rows -> Invoices, reading every value with code, using Gemini's map.
Nothing here decides what's wrong: unreadable values become Cell.problem, and rules.py reports them."""
from .columns import column_index
from .errors import BadValue, ParseFailed
from .file_map import LINE_FIELDS
from .line_types import classify_line, normalize_signs
from .records import Cell, Invoice, Line
from .values import parse_date, parse_money, parse_quantity

KEY_FIELDS = ("item_code", "quantity", "unit_price", "line_total")  # a line has at least one of these


def read_invoices(table, file_map):
    rows, skipped = find_line_rows(table, file_map)
    groups = group_rows_by_invoice_number(table, file_map, rows)
    return [read_invoice(table, file_map, group, skipped) for group in groups]


def only_invoice(invoices):
    """One invoice per file, for now (decision #10)."""
    if len(invoices) > 1:
        numbers = ", ".join(invoice.number or "?" for invoice in invoices[:5])
        raise ParseFailed(f"This file holds {len(invoices)} invoices ({numbers}). "
                          "Upload them one file at a time.")
    return invoices[0]


def find_line_rows(table, file_map):
    """-> (line rows, skipped rows) between the map's first and last line row.
    Blank rows are ignored; rows with none of KEY_FIELDS are skipped (and reported later)."""
    last = file_map.last_data_row or len(table.rows)
    rows, skipped = [], []
    for row_no in range(file_map.first_data_row, last + 1):
        if table.is_blank(row_no):
            continue
        has_key_field = any(_text(table, row_no, getattr(file_map, f)) for f in KEY_FIELDS)
        (rows if has_key_field else skipped).append(row_no)
    return rows, skipped


def group_rows_by_invoice_number(table, file_map, rows):
    """A number in a column: a new value starts a new invoice, and a blank cell continues the
    current one. A number in one cell, or none at all: the whole file is one invoice."""
    location = file_map.invoice_number
    if location.column is None or location.row is not None:
        return [rows]
    groups, current = [], None
    for row_no in rows:
        number = _text(table, row_no, location.column)
        if not groups or (number and current and number != current):
            groups.append([])
        if number:
            current = number
        groups[-1].append(row_no)
    return groups or [rows]


def read_invoice(table, file_map, rows, skipped):
    decimal, order = file_map.decimal_separator, file_map.date_order
    return Invoice(
        number=read_header_field(table, file_map.invoice_number, rows) or None,
        vendor=read_header_field(table, file_map.vendor_name, rows) or None,
        date=read_cell(read_header_field(table, file_map.invoice_date, rows), parse_date, order),
        total=read_cell(read_header_field(table, file_map.total, rows), parse_money, decimal),
        lines=[read_line(table, file_map, row_no, position)
               for position, row_no in enumerate(rows, start=1)],
        skipped_rows=skipped,
    )


def read_line(table, file_map, row_no, position):
    decimal = file_map.decimal_separator
    text = {field: _text(table, row_no, getattr(file_map, field)) for field in LINE_FIELDS}
    quantity = read_cell(text["quantity"], parse_quantity, decimal)
    unit_price = read_cell(text["unit_price"], parse_money, decimal)
    line_total = read_cell(text["line_total"], parse_money, decimal)
    line_type, guessed = classify_line(_text(table, row_no, file_map.type_column),
                                       text["description"], quantity.value, unit_price.value,
                                       line_total.value, file_map)
    line = Line(
        row=row_no,
        position=position,
        line_type=line_type,
        type_guessed=guessed,
        item_code=text["item_code"] or None,
        description=text["description"] or None,
        unit=text["unit"].upper() or None,
        note=text["note"] or None,
        quantity=quantity,
        unit_price=unit_price,
        line_total=line_total,
    )
    return normalize_signs(line)


def read_header_field(table, location, rows):
    """One cell, or the first non-blank value in its column on the line rows, minus its label."""
    if location.column is None:
        return ""
    row_nos = [location.row] if location.row is not None else rows
    text = next((t for t in (_text(table, r, location.column) for r in row_nos) if t), "")
    if location.after_label and location.after_label in text:
        text = text.split(location.after_label, 1)[1].strip()
    return text


def read_cell(text, parse, convention):
    """The one place a BadValue becomes Cell.problem. The original text is always kept."""
    try:
        return Cell(text=text, value=parse(text, convention))
    except BadValue as err:
        return Cell(text=text, problem=str(err))


def _text(table, row_no, letter):
    index = column_index(letter)
    return "" if index is None else table.cell(row_no, index)
