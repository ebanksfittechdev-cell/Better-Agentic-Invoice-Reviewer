"""The data passed between parsing steps. Data only, plus a few small helpers."""
from dataclasses import dataclass, field


@dataclass
class Table:
    """The file as rows of text cells. rows[0] is the file's row 1."""
    rows: list[list[str]]
    width: int  # the most cells any row has

    def cell(self, row_no, col):
        """Text at a 1-based row number and a 0-based column; "" past the end of a short row."""
        row = self.rows[row_no - 1]
        return row[col] if col < len(row) else ""

    def is_blank(self, row_no):
        return not any(self.rows[row_no - 1])


@dataclass
class Cell:
    """One value read from the file, and the text it came from."""
    text: str = ""              # exactly as in the file ("" if blank)
    value: object = None        # Decimal or date once read; None if blank or unreadable
    problem: str | None = None  # why the text couldn't be read

    @property
    def blank(self):
        return not self.text


@dataclass
class Line:
    row: int | None   # the file's row number, so messages point where the user can look
    position: int     # 1, 2, 3... on the invoice (used when there's no row, e.g. a saved draft)
    line_type: str    # item | credit | allowance
    item_code: str | None
    description: str | None
    unit: str | None
    note: str | None
    quantity: Cell
    unit_price: Cell
    line_total: Cell
    type_guessed: bool = False   # no marker: read as a credit from its negative total
    signs_flipped: bool = False  # a credit's negative quantity/price was made positive

    @property
    def label(self):
        return f"Row {self.row}" if self.row else f"Line {self.position}"


@dataclass
class Invoice:
    number: str | None
    vendor: str | None
    date: Cell
    total: Cell
    lines: list[Line]
    skipped_rows: list[int] = field(default_factory=list)  # rows with no item, qty, price or total


@dataclass
class Report:
    """The only place messages are collected. Errors block saving; warnings don't."""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, message):
        self.errors.append(message)

    def warn(self, message):
        self.warnings.append(message)
