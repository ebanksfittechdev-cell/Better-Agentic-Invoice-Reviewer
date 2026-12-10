from datetime import date
from decimal import Decimal
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import func
from sqlalchemy.orm import defer, joinedload

from helper import money, iso, current_store
from invoice_parser import DraftError, ask_gemini, check_draft
from models import Invoice, InvoiceLine, Upload, Vendor, db

invoice_bp = Blueprint("invoices", __name__)

MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # keep in step with the frontend (src/invoices/utils/uploadFile.js)
ALLOWED_EXTENSIONS = (".json", ".csv")


def _invoice_row(i):
    """One invoice as the list shows it. Also the shape /upload/save returns."""
    return {
        "id": i.id,
        "vendor_id": i.vendor_id,
        "invoice_number": i.invoice_number,
        "invoice_date": iso(i.invoice_date),
        "total": money(i.total),
    }


def _upload_row(u):
    """One upload as the Uploads table shows it. get_upload adds the file's text to this."""
    return {
        "id": u.id,
        "original_filename": u.original_filename,
        "size_bytes": u.size_bytes,
        "uploaded_at": iso(u.uploaded_at),
        "status": u.status,  # parsed | failed | saved | discarded
        "error": u.error,  # why parsing failed; None otherwise
        "invoice_id": u.invoice_id,
        "invoice_number": u.invoice.invoice_number if u.invoice else None,
    }


def _dec(value):
    """'22.00' -> Decimal('22.00'). Only for strings check_draft already cleaned."""
    return None if value is None else Decimal(value)


@invoice_bp.route("/api/invoices")
def list_invoices():
    store = current_store()
    invoices = (
        Invoice.query.filter_by(user_id=store.id)
        .order_by(Invoice.invoice_date.desc())
        .all()
    )
    return jsonify([_invoice_row(i) for i in invoices])


@invoice_bp.route("/api/invoices/<int:invoice_id>/review")
def review_invoice(invoice_id):
    """All checks live on the model as @property; see Invoice.review in models.py."""
    store = current_store()
    invoice = Invoice.query.filter_by(id=invoice_id, user_id=store.id).first_or_404()
    return jsonify(invoice.review)


@invoice_bp.route("/api/invoices/upload", methods=["POST"])
def upload_invoice():
    """Multipart field `file` (.json or .csv, up to 2 MB) -> 201 { upload_id, draft, warnings }.

    Stores the raw file in `uploads` and has Gemini read it into a draft for the preview.
    Nothing is written to the invoice tables here; that's /upload/save's job. The frontend keeps
    the draft and sends it back there.
    Files rejected before parsing aren't stored. Files that reach Gemini always are, marked
    `parsed` or `failed`.
    """
    store = current_store()

    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify({"error": "No file was sent."}), 400
    filename = Path(file.filename).name  # drop any folder path the browser included
    if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Only .json and .csv files can be uploaded."}), 400

    data = file.read()
    if not data:
        return jsonify({"error": "That file is empty."}), 400
    if len(data) > MAX_UPLOAD_BYTES:
        return jsonify({"error": "That file is over 2 MB."}), 413
    try:
        text = data.decode("utf-8-sig")  # -sig: drops the BOM Excel puts at the start of CSVs
    except UnicodeDecodeError:
        return jsonify({"error": "That file isn't plain text (UTF-8)."}), 400

    upload = Upload(user_id=store.id, original_filename=filename, size_bytes=len(data), data=data)
    db.session.add(upload)

    try:
        draft, warnings = check_draft(ask_gemini(text, filename), store)
    except DraftError as err:  # Gemini answered, but no usable invoice came out
        upload.status, upload.error = "failed", "; ".join([err.message, *err.details])
        db.session.commit()
        return jsonify({"error": err.message, "details": err.details}), 422
    except Exception:  # Gemini unreachable, timed out, bad key, ...
        current_app.logger.exception("Invoice parse failed")
        upload.status, upload.error = "failed", "The parser couldn't be reached."
        db.session.commit()
        return jsonify({"error": "Couldn't read the file right now. Try again in a minute."}), 502

    db.session.commit()  # status stays "parsed" (read, not saved) until /upload/save
    return jsonify({"upload_id": upload.id, "draft": draft, "warnings": warnings}), 201


@invoice_bp.route("/api/invoices/upload/save", methods=["POST"])
def save_upload():
    """JSON { upload_id, draft } -> 201 { invoice }. Saves the previewed draft as an invoice.

    The draft is the one /upload returned, sent back by the browser. It's saved as sent, but
    check_draft runs again first (no Gemini call): the browser's copy can't be trusted, and its
    strings have to become Decimals and dates anyway. A normal save always passes.
    Vendor, invoice, lines and the upload's status are committed together or not at all.
    """
    store = current_store()

    body = request.get_json(silent=True) or {}
    upload_id, raw = body.get("upload_id"), body.get("draft")
    if not isinstance(upload_id, int) or isinstance(upload_id, bool) or not isinstance(raw, dict):
        return jsonify({"error": "Send upload_id and draft."}), 400

    upload = Upload.query.filter_by(id=upload_id, user_id=store.id).first()
    if upload is None:
        return jsonify({"error": "Upload not found."}), 404
    if upload.status == "saved":
        return jsonify({"error": "This upload was already saved."}), 409
    if upload.status != "parsed":
        return jsonify({"error": "This upload couldn't be read, so it can't be saved."}), 409

    try:
        draft, _warnings = check_draft(raw, store)
    except DraftError as err:
        return jsonify({"error": err.message, "details": err.details}), 422
    if not draft["vendor_name"]:
        return jsonify({"error": "The invoice needs a vendor name."}), 422
    # the chat agent finds invoices by number (agent_tools.get_invoice), so numbers stay unique
    if Invoice.query.filter_by(user_id=store.id, invoice_number=draft["invoice_number"]).first():
        return jsonify({"error": f"You already have an invoice numbered {draft['invoice_number']}."}), 409

    # same case-insensitive match check_draft used for its "isn't one of your vendors" warning
    vendor = Vendor.query.filter(Vendor.user_id == store.id,
                                 func.lower(Vendor.name) == draft["vendor_name"].lower()).first()
    if vendor is None:
        vendor = Vendor(user_id=store.id, name=draft["vendor_name"])

    invoice = Invoice(
        user_id=store.id,
        vendor=vendor,
        invoice_number=draft["invoice_number"],
        invoice_date=date.fromisoformat(draft["invoice_date"]),
        total=_dec(draft["total"]),
    )
    invoice.lines = [
        InvoiceLine(
            line_type=line["line_type"],
            item_code=line["item_code"],
            description=line["description"],
            quantity=_dec(line["quantity"]),
            unit=line["unit"],
            unit_price=_dec(line["unit_price"]),
            line_total=_dec(line["line_total"]),
            handwritten_note=line["handwritten_note"],
        )
        for line in draft["lines"]
    ]
    upload.status, upload.invoice = "saved", invoice
    db.session.add(invoice)
    db.session.commit()
    return jsonify({"invoice": _invoice_row(invoice)}), 201


@invoice_bp.route("/api/uploads")
def list_uploads():
    """Every file this store has uploaded, newest first. The file contents aren't included;
    GET /api/uploads/<id> has them."""
    store = current_store()
    uploads = (
        Upload.query.filter_by(user_id=store.id)
        .options(
            defer(Upload.data),  # leave the file bodies (up to 2 MB each) in the database
            joinedload(Upload.invoice),  # invoice numbers in the same query, not one per row
        )
        .order_by(Upload.uploaded_at.desc(), Upload.id.desc())
        .all()
    )
    return jsonify([_upload_row(u) for u in uploads])


@invoice_bp.route("/api/uploads/<int:upload_id>")
def get_upload(upload_id):
    """One upload for the modal: the same fields as the list, plus the file's text exactly as uploaded."""
    store = current_store()
    upload = Upload.query.filter_by(id=upload_id, user_id=store.id).first()
    if upload is None:  # doesn't exist, or belongs to another store
        return jsonify({"error": "Upload not found."}), 404
    return jsonify({
        **_upload_row(upload),
        # plain utf-8, not utf-8-sig: a BOM is kept, so this matches the stored bytes.
        # Every stored file is valid UTF-8 (upload_invoice checks), so "replace" changes nothing
        # today; it only stops a future non-text row from causing a 500.
        "text": upload.data.decode("utf-8", errors="replace"),
    })
