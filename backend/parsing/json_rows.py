"""Step 2, JSON only: nested JSON as rows, so the rest of parsing treats JSON like a CSV.

  {"invoice": {"number": "INV-1", "lines": [{"qty": "2"}, {"qty": "5"}]}}
    ->  ["invoice.number", "invoice.lines.qty"]
        ["INV-1",          "2"]
        ["INV-1",          "5"]

Each line row carries the fields above it, so a file holding several invoices gives rows with
different invoice numbers instead of losing all but one.
"""


def flatten_json(data):
    records = _records(data, inherited={}, prefix="")
    header = list(dict.fromkeys(key for record in records for key in record))
    return [header] + [[_as_text(record.get(key)) for key in header] for record in records]


def _records(node, inherited, prefix):
    """One flat dict per line item, each including every field above it."""
    if isinstance(node, list):
        return [record for item in node if isinstance(item, dict)
                for record in _records(item, inherited, prefix)]
    if not isinstance(node, dict):
        return []
    fields, lists = _split_fields(node, prefix)
    fields = {**inherited, **fields}
    if not lists:
        return [fields]
    path, items = _longest(lists)  # the line items (or, one level up, the invoices)
    return _records(items, fields, f"{path}.")


def _split_fields(node, prefix):
    """-> ({path: plain value}, [(path, list of objects)]), walking into nested objects."""
    fields, lists = {}, []
    for key, value in node.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            nested_fields, nested_lists = _split_fields(value, f"{path}.")
            fields.update(nested_fields)
            lists += nested_lists
        elif isinstance(value, list) and any(isinstance(item, dict) for item in value):
            lists.append((path, value))
        else:
            fields[path] = value
    return fields, lists


def _longest(lists):
    return max(lists, key=lambda found: len(found[1]))


def _as_text(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return ", ".join(_as_text(item) for item in value)
    return str(value)
