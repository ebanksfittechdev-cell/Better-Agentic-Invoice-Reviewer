"""Step 4: one cell's text -> a value, by the file's conventions.
Pure functions: each returns a value (None if blank) or raises BadValue. They never round or guess."""
import re
from datetime import date, datetime
from decimal import Decimal

from .errors import BadValue

CENT = Decimal("0.01")  # money is stored in cents (Numeric(10, 2))
MAX_DIGITS = 20         # longer than this isn't an amount on an invoice
_DOT_STYLE = re.compile(r"\d{1,3}(,\d{3})+(\.\d+)?|\d+(\.\d+)?|\.\d+")    # 1,234.50  1234.5  .50
_COMMA_STYLE = re.compile(r"\d{1,3}(\.\d{3})+(,\d+)?|\d+(,\d+)?|,\d+")  # 1.234,50  1234,5  ,50
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}([T ].*)?")                    # 2026-11-03, maybe a time after
_MONTH_FORMATS = ("%b %d %Y", "%d %b %Y", "%B %d %Y", "%d %B %Y")      # Nov 3 2026, 3 November 2026


# ---------- numbers ----------
def parse_money(text, decimal="dot"):
    """"$1,234.50", "(44.00)", "44.00-" -> Decimal. At most 2 decimal places: never rounded."""
    number = _number(text, decimal)
    if number is not None and number != number.quantize(CENT):
        raise BadValue(f'"{text}" has more than 2 decimal places')
    return number


def parse_quantity(text, decimal="dot"):
    """Any number of decimals (weights like 12.375). Words like "twelve" aren't numbers."""
    return _number(text, decimal)


def _number(text, decimal):
    text = (text or "").strip()
    if not text:
        return None
    negative, digits = _read_sign(_strip_currency(text))
    number = _to_decimal(digits, decimal, text)
    return -number if negative else number


def _strip_currency(text):
    """Drop currency symbols and every kind of space (some exports separate thousands with them)."""
    return re.sub(r"[$€£\s]", "", text)


def _read_sign(text):
    """-> (negative, the rest). Understands -44.00, (44.00) and 44.00-."""
    if text.startswith("(") and text.endswith(")"):
        return True, text[1:-1]
    if text.startswith("-"):
        return True, text[1:]
    if text.endswith("-"):
        return True, text[:-1]
    return False, text


def _to_decimal(digits, decimal, original):
    """Apply the file's decimal style strictly: in a dot file "24,50" isn't a number."""
    style = _COMMA_STYLE if decimal == "comma" else _DOT_STYLE
    if len(digits) > MAX_DIGITS or not style.fullmatch(digits):
        raise BadValue(f'"{original}" isn\'t a number')
    if decimal == "comma":
        digits = digits.replace(".", "").replace(",", ".")
    else:
        digits = digits.replace(",", "")
    return Decimal(digits)


# ---------- dates ----------
def parse_date(text, order="unknown"):
    """"2026-11-03" always works. "03/11/2026" is read in the file's order; with "unknown", only
    when the numbers settle it (25/11/2026 can only be day-first). Then month names: "Nov 3, 2026"."""
    text = (text or "").strip()
    if not text:
        return None
    if _ISO_DATE.fullmatch(text):
        return _make_date(text, text[0:4], text[5:7], text[8:10])
    parts = re.split(r"[/.\-]", text)
    if len(parts) == 3 and all(part.isdigit() for part in parts):
        return _make_date(text, *_ordered_parts(text, parts, order))
    return _month_name_date(text)


def _ordered_parts(text, parts, order):
    """-> (year, month, day), still as text."""
    a, b, c = parts
    if len(a) == 4:  # 2026/11/03
        return a, b, c
    if order == "DMY" or (order == "unknown" and int(a) > 12):
        return c, b, a
    if order == "MDY" or (order == "unknown" and (int(b) > 12 or a == b)):
        return c, a, b
    raise BadValue(f'"{text}" could be day-first or month-first')


def _make_date(text, year, month, day):
    year = int(year) + (2000 if len(year) == 2 else 0)
    try:
        return date(year, int(month), int(day))
    except ValueError:
        raise BadValue(f'"{text}" isn\'t a real date') from None


def _month_name_date(text):
    cleaned = " ".join(re.sub(r"[,.]", " ", text).split())  # "Nov. 3, 2026" -> "Nov 3 2026"
    for fmt in _MONTH_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            pass
    raise BadValue(f'"{text}" isn\'t a date')
