"""Step 4: what kind of line each row is, and the one place a credit's sign lives.
Rule: quantity and unit price are always positive. The line type says whether the line total adds
money (item) or takes it off (credit, allowance)."""
from dataclasses import replace

ITEM, CREDIT, ALLOWANCE = "item", "credit", "allowance"
LINE_TYPES = (ITEM, CREDIT, ALLOWANCE)


def classify_line(type_text, description, quantity, unit_price, line_total, file_map):
    """-> (line_type, guessed). In order: the type column, words in the description, then a
    negative total, which is read as a credit (guessed=True: nothing in the file said so).
    The guess is only made when the total is the only negative number: a negative quantity or
    price with nothing marking the line stays an item, so the rules block it for the user to fix."""
    marked = _type_from_marker(type_text, file_map)
    if marked:
        return marked, False
    worded = _type_from_words(description, file_map)
    if worded:
        return worded, False
    if _negative(line_total) and not (_negative(quantity) or _negative(unit_price)):
        return CREDIT, True
    return ITEM, False


def normalize_signs(line):
    """Credit and allowance lines: a negative quantity or price becomes positive (signs_flipped).
    Item lines are left alone: a negative there is an error for the rules, not something to fix."""
    if line.line_type == ITEM:
        return line
    quantity, flipped_quantity = _positive(line.quantity)
    unit_price, flipped_price = _positive(line.unit_price)
    if not (flipped_quantity or flipped_price):
        return line
    return replace(line, quantity=quantity, unit_price=unit_price, signs_flipped=True)


def _type_from_marker(type_text, file_map):
    wanted = (type_text or "").strip().lower()
    if not wanted:
        return None
    return next((marker.line_type for marker in file_map.type_markers
                 if marker.value.strip().lower() == wanted), None)


def _type_from_words(description, file_map):
    words = (description or "").lower()
    if any(word and word.lower() in words for word in file_map.allowance_words):
        return ALLOWANCE
    if any(word and word.lower() in words for word in file_map.credit_words):
        return CREDIT
    return None


def _negative(value):
    return value is not None and value < 0


def _positive(cell):
    """-> (cell, flipped). A negative value is made positive; the original text is kept."""
    if cell.value is None or cell.value >= 0:
        return cell, False
    return replace(cell, value=-cell.value), True
