"""Invoice <-> the JSON draft the preview shows and /upload/save sends back.
Draft values are canonical text: "24.50", "2", "2026-11-03"."""
from helper import iso, money

from .errors import MalformedDraft
from .reader import read_cell
from .records import Invoice, Line
from .values import parse_date, parse_money, parse_quantity

HEADER_KEYS = ("invoice_number", "vendor_name", "invoice_date", "total")
LINE_KEYS = ("line_type", "item_code", "description", "quantity", "unit", "unit_price",
             "line_total", "handwritten_note")


def invoice_to_draft(invoice):
    return {
        "invoice_number": invoice.number,
        "vendor_name": invoice.vendor,
        "invoice_date": _date_text(invoice.date),
        "total": _money_text(invoice.total),
        "lines": [_line_to_draft(line) for line in invoice.lines],
    }


def draft_to_invoice(raw):
    """The reverse, for a draft sent to save. Raises MalformedDraft if it isn't shaped like one.
    Values that don't read become Cell.problem, so the rules report them like any other."""
    if not isinstance(raw, dict) or not isinstance(raw.get("lines") or [], list):
        raise MalformedDraft
    header = {key: _field(raw, key) for key in HEADER_KEYS}
    lines = [_line_from_draft(line, position)
             for position, line in enumerate(raw.get("lines") or [], start=1)]
    return Invoice(
        number=header["invoice_number"],
        vendor=header["vendor_name"],
        date=read_cell(header["invoice_date"] or "", parse_date, "YMD"),
        total=read_cell(header["total"] or "", parse_money, "dot"),
        lines=lines,
    )


def _line_to_draft(line):
    return {
        "row": line.row,
        "line_type": line.line_type,
        "item_code": line.item_code,
        "description": line.description,
        "quantity": _quantity_text(line.quantity),
        "unit": line.unit,
        "unit_price": _money_text(line.unit_price),
        "line_total": _money_text(line.line_total),
        "handwritten_note": line.note,
    }


def _line_from_draft(raw_line, position):
    if not isinstance(raw_line, dict):
        raise MalformedDraft
    text = {key: _field(raw_line, key) for key in LINE_KEYS}
    row = raw_line.get("row")
    return Line(
        row=row if isinstance(row, int) and not isinstance(row, bool) else None,
        position=position,
        line_type=(text["line_type"] or "item").lower(),
        item_code=text["item_code"],
        description=text["description"],
        unit=(text["unit"] or "").upper() or None,
        note=text["handwritten_note"],
        quantity=read_cell(text["quantity"] or "", parse_quantity, "dot"),
        unit_price=read_cell(text["unit_price"] or "", parse_money, "dot"),
        line_total=read_cell(text["line_total"] or "", parse_money, "dot"),
    )


def _field(raw, key):
    """A draft value as stripped text, or None. Anything that isn't text or a number is malformed."""
    value = raw.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise MalformedDraft
    return str(value).strip() or None


# a value that couldn't be read keeps its original text, so the user can see and fix it
def _money_text(cell):
    return money(cell.value) if cell.value is not None else (cell.text or None)


def _quantity_text(cell):
    return f"{cell.value.normalize():f}" if cell.value is not None else (cell.text or None)


def _date_text(cell):
    return iso(cell.value) if cell.value is not None else (cell.text or None)
