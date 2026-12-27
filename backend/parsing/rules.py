"""Step 6: every check on an invoice, one small function each. The only module that writes
messages. Errors block saving; warnings are shown and don't."""
from datetime import date
from decimal import Decimal

from sqlalchemy import func

from helper import money
from models import TOL, ZERO, Invoice as InvoiceRow, Vendor

from .line_types import ITEM, LINE_TYPES
from .records import Report

MAX_AMOUNT = Decimal("100000")  # any one amount above this is likely misread
MAX_AGE_DAYS = 2 * 365          # invoices older than this are likely a misread date


def check_invoice(invoice, store):
    report = Report()
    check_unreadable_cells(invoice, report)
    check_header(invoice, report)
    for line in invoice.lines:
        check_line(line, report)
    check_total(invoice, report)
    check_against_store(invoice, store, report)
    check_reading_notes(invoice, report)
    return report


def check_line(line, report):
    if not check_line_type(line, report):
        return
    check_required_fields(line, report)
    check_signs(line, report)
    check_zero_values(line, report)
    check_line_math(line, report)
    check_amount_size(line, report)


# ---------- the whole invoice ----------
def check_unreadable_cells(invoice, report):
    """Every value the reader couldn't read is an error, quoting the original text."""
    for label, cell in _all_cells(invoice):
        if cell.problem:
            report.error(f"{label}: {cell.problem}.")


def check_header(invoice, report):
    if not invoice.number:
        report.error("The invoice needs an invoice number.")
    day = invoice.date.value
    if invoice.date.blank:
        report.error("The invoice needs a date.")
    elif day and day > date.today():
        report.warn(f"The invoice date {day.isoformat()} is in the future.")
    elif day and (date.today() - day).days > MAX_AGE_DAYS:
        report.warn(f"The invoice date {day.isoformat()} is more than 2 years ago.")
    if not invoice.lines:
        report.error("The invoice has no lines.")


def check_total(invoice, report):
    if invoice.total.blank:
        report.warn("No invoice total found, so the total can't be checked.")
    total = invoice.total.value
    if total is None:
        return
    lines_sum = sum((line.line_total.value or ZERO for line in invoice.lines), ZERO)
    if abs(total - lines_sum) > TOL:
        report.warn(f"The lines add up to ${money(lines_sum)}, "
                    f"but the invoice total is ${money(total)}.")
    if total < 0:
        report.warn(f"The invoice total is negative (${money(total)}): a credit memo?")
    if abs(total) > MAX_AMOUNT:
        report.warn(f"The invoice total ${money(total)} looks too large.")


def check_against_store(invoice, store, report):
    """Errors here are the ones save would refuse anyway, so the preview shows them first."""
    if not invoice.vendor:
        report.error("The invoice needs a vendor name.")
    elif not _store_has_vendor(store, invoice.vendor):
        report.warn(f'"{invoice.vendor}" isn\'t one of your vendors yet. Saving will add it.')
    if invoice.number and _store_has_invoice(store, invoice.number):
        report.error(f"You already have an invoice numbered {invoice.number}.")


def check_edits(invoice, original, report):
    """What the user may not change in the preview: which lines there are, and the vendor's
    handwritten notes (they're evidence). `original` is the invoice as read from the file."""
    if original is None:
        report.error("This upload was read before editing was possible. Upload the file again.")
        return
    if len(invoice.lines) != len(original.lines):
        report.error("Lines can't be added or removed. Upload a corrected file instead.")
        return
    for line, before in zip(invoice.lines, original.lines):
        if line.row != before.row:
            report.error(f"{before.label}: lines can't be reordered.")
        elif line.note != before.note:
            report.error(f"{before.label}: the handwritten note can't be edited.")


def check_reading_notes(invoice, report):
    """What the reader did that the user should know about. Warnings only."""
    for row in invoice.skipped_rows:
        report.warn(f"Row {row} was skipped: it has no item, quantity, price or total.")
    for line in invoice.lines:
        if line.type_guessed:
            report.warn(f"{line.label} has a negative total and nothing marking its type, "
                        "so it was read as a credit.")
    if any(line.signs_flipped for line in invoice.lines):
        report.warn("Negative quantities or prices on credit and allowance lines were read as "
                    "positive: the line total carries the minus sign.")


# ---------- one line ----------
def check_line_type(line, report):
    if line.line_type in LINE_TYPES:
        return True
    report.error(f'{line.label}: unknown line type "{line.line_type}".')
    return False


def check_required_fields(line, report):
    needed = ("quantity", "unit_price", "line_total") if line.line_type == ITEM else ("line_total",)
    for field in needed:
        if getattr(line, field).blank:
            report.error(f"{line.label} needs a {field.replace('_', ' ')}.")
    if line.line_type == ITEM and not line.item_code:
        report.warn(f"{line.label} has no item code, so its price can't be checked against "
                    "your agreement.")


def check_signs(line, report):
    qty, price, total = _values(line)
    if line.line_type == ITEM:
        if _negative(qty):
            report.error(f"{line.label}: an item line can't have a negative quantity. "
                         "Fix it, or mark the line as a credit.")
        if _negative(price):
            report.error(f"{line.label}: an item line can't have a negative unit price.")
        if _negative(total):
            report.error(f"{line.label}: an item line can't subtract money. "
                         "Mark it as a credit or allowance if it is one.")
    else:
        if _negative(qty) or _negative(price):
            report.error(f"{line.label}: quantity and unit price are positive on "
                         f"{line.line_type} lines; the line total carries the minus sign.")
        if total is not None and total > 0:
            report.error(f"{line.label}: this {line.line_type} line adds ${money(total)} "
                         "instead of subtracting it.")


def check_zero_values(line, report):
    if line.line_type != ITEM:
        return
    qty, price, total = _values(line)
    if qty == 0 and total:
        report.error(f"{line.label}: the quantity is 0 but the line charges ${money(total)}.")
    elif qty == 0:
        report.warn(f"{line.label}: quantity 0 (not shipped?).")
    if price == 0 and qty:
        report.warn(f"{line.label}: the unit price is $0.00 (free goods?).")


def check_line_math(line, report):
    qty, price, total = _values(line)
    if qty is None or price is None or total is None:
        return
    expected = (qty * price).quantize(TOL)
    if line.line_type != ITEM:
        expected = -expected
    if abs(total - expected) > TOL:
        report.warn(f"{line.label}: {qty.normalize():f} × ${money(price)} = ${money(expected)}, "
                    f"but the line total is ${money(total)}.")


def check_amount_size(line, report):
    for name, cell in (("unit price", line.unit_price), ("line total", line.line_total)):
        if cell.value is not None and abs(cell.value) > MAX_AMOUNT:
            report.warn(f"{line.label}: {name} ${money(cell.value)} looks too large.")


# ---------- helpers ----------
def _values(line):
    return line.quantity.value, line.unit_price.value, line.line_total.value


def _negative(value):
    return value is not None and value < 0


def _all_cells(invoice):
    yield "Invoice date", invoice.date
    yield "Invoice total", invoice.total
    for line in invoice.lines:
        yield f"{line.label} quantity", line.quantity
        yield f"{line.label} unit price", line.unit_price
        yield f"{line.label} line total", line.line_total


def _store_has_vendor(store, name):
    return Vendor.query.filter(Vendor.user_id == store.id,
                               func.lower(Vendor.name) == name.lower()).first() is not None


def _store_has_invoice(store, number):
    return InvoiceRow.query.filter_by(user_id=store.id, invoice_number=number).first() is not None
