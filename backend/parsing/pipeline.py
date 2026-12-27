"""Reading one uploaded invoice file, step by step. Each step is one call into its own module;
this file has no logic of its own."""
from dataclasses import dataclass

from .drafts import draft_to_invoice, invoice_to_draft
from .file_map import FileMap, ask_for_file_map, validate_file_map
from .reader import only_invoice, read_invoices
from .records import Invoice, Report
from .rules import check_edits, check_invoice
from .table import read_table


@dataclass
class ParsedUpload:
    draft: dict        # what the preview shows, and what save sends back
    file_map: FileMap  # Gemini's map, kept for debugging a bad read
    report: Report     # errors (block saving) and warnings (don't)


def parse_upload(text, filename, store) -> ParsedUpload:
    """Read one uploaded invoice file. Raises ParseFailed or GeminiUnavailable."""
    table = read_table(text, filename)            # 2. split into rows of text     (csv / json)
    file_map = ask_for_file_map(table, filename)  # 3. where each field is        (Gemini)
    validate_file_map(file_map, table)            #    ...and it points inside the file
    invoices = read_invoices(table, file_map)     # 4–5. read every value, group by invoice number
    invoice = only_invoice(invoices)              #    one invoice per file, for now
    report = check_invoice(invoice, store)        # 6. errors block, warnings don't
    return ParsedUpload(invoice_to_draft(invoice), file_map, report)


def check_saved_draft(raw, store, parsed_draft) -> tuple[Invoice, Report]:
    """The same rules, on the (edited) draft the browser sends to /upload/check or /upload/save,
    plus what the user may not edit, compared with the draft the parser stored.
    Raises MalformedDraft."""
    invoice = draft_to_invoice(raw)                          # re-read every value
    original = draft_to_invoice(parsed_draft) if parsed_draft else None
    report = check_invoice(invoice, store)                   # errors block, warnings don't
    check_edits(invoice, original, report)                   # notes and lines stay as read
    return invoice, report
