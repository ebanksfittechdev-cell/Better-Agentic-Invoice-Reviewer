"""
Tools the invoice agent can call (agent.py registers them on the Agent).

Every tool is scoped to the store the chat belongs to: ADK passes tool_context in automatically
(the model never sees it) and tool_context.user_id is the str(store.id) the chat route started with.
The model reads each tool's docstring to decide when and how to call it.
"""
from datetime import date

from google.adk.tools import ToolContext

from helper import iso, money
from models import Invoice

# Tools read the Flask DB, which needs an app context. app.py hands us the app
# (importing app.py here would be a circular import).
_flask_app = None


def init_tools(flask_app):
    global _flask_app
    _flask_app = flask_app


def get_invoice(invoice_number: str, tool_context: ToolContext) -> dict:
    """Fetch an invoice by its invoice number (e.g. "INV-10293").

    Returns the vendor, line items, totals, and the discrepancies the deterministic
    checks found (price mismatches, missing allowances, math and total errors).
    """
    store_id = int(tool_context.user_id)
    with _flask_app.app_context():
        invoice = Invoice.query.filter_by(user_id=store_id, invoice_number=invoice_number).first()
        if not invoice:
            return {"error": f"No invoice {invoice_number} found."}
        return invoice.review


def list_invoices(
    tool_context: ToolContext, start_date: str | None = None, end_date: str | None = None
) -> dict:
    """List the store's invoices, newest first, optionally only those dated within a range.

    Args:
        start_date: Earliest invoice date to include, YYYY-MM-DD (inclusive). Omit for no lower bound.
        end_date: Latest invoice date to include, YYYY-MM-DD (inclusive). Omit for no upper bound.

    Returns a summary per invoice: number, date, vendor, total, status, how many issues were
    flagged, and the amount at risk. Call get_invoice with an invoice number for full detail.
    """
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
    except ValueError:
        return {"error": "Dates must be in YYYY-MM-DD format."}

    store_id = int(tool_context.user_id)
    with _flask_app.app_context():
        query = Invoice.query.filter_by(user_id=store_id)
        if start:
            query = query.filter(Invoice.invoice_date >= start)
        if end:
            query = query.filter(Invoice.invoice_date <= end)
        invoices = query.order_by(Invoice.invoice_date.desc()).all()
        return {
            "count": len(invoices),
            "invoices": [
                {
                    "invoice_number": i.invoice_number,
                    "invoice_date": iso(i.invoice_date),
                    "vendor": i.vendor.name,
                    "total": money(i.total),
                    "status": i.status,
                    "issue_count": len(i.issues),
                    "amount_at_risk": money(i.amount_at_risk),
                }
                for i in invoices
            ],
        }
