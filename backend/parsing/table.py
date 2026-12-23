"""Step 2: the file as rows of text cells. A library does the splitting; nothing is interpreted."""
import csv
import io
import json

from .errors import ParseFailed
from .json_rows import flatten_json
from .records import Table

SNIFF_CHARS = 20_000      # enough of the file for the csv library to detect the separator
DELIMITERS = ",;\t|"


def read_table(text, filename):
    rows = read_json_rows(text) if filename.lower().endswith(".json") else read_csv_rows(text)
    rows = [[cell.strip() for cell in row] for row in rows]
    if not any(any(row) for row in rows):
        raise ParseFailed("The file has no rows.")
    return Table(rows=rows, width=max(len(row) for row in rows))


def read_csv_rows(text):
    return list(csv.reader(io.StringIO(text), _detect_dialect(text)))


def read_json_rows(text):
    try:
        data = json.loads(text, parse_float=str, parse_int=str)  # numbers kept exactly as written
    except json.JSONDecodeError as err:
        raise ParseFailed(f"The file isn't valid JSON ({err.msg}, line {err.lineno}).") from None
    return flatten_json(data)


def _detect_dialect(text):
    try:
        return csv.Sniffer().sniff(text[:SNIFF_CHARS], delimiters=DELIMITERS)
    except csv.Error:  # a single column, or too irregular to tell: read it as plain commas
        return csv.excel
