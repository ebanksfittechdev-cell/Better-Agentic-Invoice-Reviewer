from io import BytesIO
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file
from sqlalchemy import func
from sqlalchemy.orm import defer, joinedload

from helper import money, iso, current_store
from models import Invoice, InvoiceLine, Upload, Vendor, db
from parsing import (GeminiUnavailable, MalformedDraft, ParseFailed, check_saved_draft,
                     invoice_to_draft, parse_upload)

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
    """Multipart field `file` (.json or .csv, up to 2 MB) -> 201 { upload_id, draft, errors, warnings }.

    Stores the raw file in `uploads` and reads it into a draft for the preview (parsing/pipeline.py).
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
        parsed = parse_upload(text, filename, store)
    except GeminiUnavailable:
        current_app.logger.exception("File map failed")
        return _fail(upload, 502, "Couldn't read the file right now. Try again in a minute.")
    except ParseFailed as err:
        return _fail(upload, 422, err.message, err.details)

    upload.parsed_draft = parsed.draft
    upload.file_map = parsed.file_map.model_dump()
    # errors don't fail the upload: the user can fix them in the preview, and save checks again
    db.session.commit()  # status stays "parsed" (read, not saved) until /upload/save
    return jsonify({"upload_id": upload.id, "draft": parsed.draft,
                    "errors": parsed.report.errors, "warnings": parsed.report.warnings}), 201


def _fail(upload, status, message, details=()):
    """Mark the upload failed (the reason shows on the Uploads tab) and answer with the error."""
    upload.status, upload.error = "failed", " ".join([message, *details])
    db.session.commit()
    return jsonify({"error": message, "details": list(details)}), status


@invoice_bp.route("/api/invoices/upload/check", methods=["POST"])
def check_upload():
    """JSON { upload_id, draft } -> 200 { errors, warnings }. Writes nothing.

    The Save button's first click: runs the same checks save will on the user's edited draft,
    so they can fix errors before the confirming click calls /upload/save.
    """
    store = current_store()
    body = request.get_json(silent=True) or {}
    upload, failed = _open_upload(body, store)
    if failed:
        return failed
    try:
        _invoice, report = check_saved_draft(body.get("draft"), store, upload.parsed_draft)
    except MalformedDraft:
        return jsonify({"error": "Send upload_id and draft."}), 400
    return jsonify({"errors": report.errors, "warnings": report.warnings})


@invoice_bp.route("/api/invoices/upload/save", methods=["POST"])
def save_upload():
    """JSON { upload_id, draft } -> 201 { invoice }. Saves the previewed draft as an invoice.

    The draft is the one /upload returned, with the user's edits, sent back by the browser.
    Every check runs again first (no Gemini call): the browser's copy can't be trusted, and a
    request can skip /upload/check. That includes what can't be edited (lines, notes).
    Vendor, invoice, lines and the upload's status are committed together or not at all.
    """
    store = current_store()
    body = request.get_json(silent=True) or {}
    upload, failed = _open_upload(body, store)
    if failed:
        return failed

    try:
        invoice, report = check_saved_draft(body.get("draft"), store, upload.parsed_draft)
    except MalformedDraft:
        return jsonify({"error": "Send upload_id and draft."}), 400
    # includes a missing vendor and a duplicate invoice number (parsing/rules.py)
    if report.errors:
        return jsonify({"error": "This invoice can't be saved yet.", "details": report.errors}), 422

    # same case-insensitive match the rules use for their "isn't one of your vendors" warning
    vendor = Vendor.query.filter(Vendor.user_id == store.id,
                                 func.lower(Vendor.name) == invoice.vendor.lower()).first()
    if vendor is None:
        vendor = Vendor(user_id=store.id, name=invoice.vendor)

    row = Invoice(user_id=store.id, vendor=vendor, invoice_number=invoice.number,
                  invoice_date=invoice.date.value, total=invoice.total.value)
    row.lines = [
        InvoiceLine(line_type=line.line_type, item_code=line.item_code,
                    description=line.description, quantity=line.quantity.value, unit=line.unit,
                    unit_price=line.unit_price.value, line_total=line.line_total.value,
                    handwritten_note=line.note)
        for line in invoice.lines
    ]
    upload.status, upload.invoice = "saved", row
    upload.saved_draft = invoice_to_draft(invoice)  # as saved, edits included; parsed_draft is untouched
    db.session.add(row)
    db.session.commit()
    return jsonify({"invoice": _invoice_row(row)}), 201


def _open_upload(body, store):
    """-> (upload, None), or (None, an error response) if it isn't this store's, still unsaved."""
    upload_id = body.get("upload_id")
    if not isinstance(upload_id, int) or isinstance(upload_id, bool):
        return None, (jsonify({"error": "Send upload_id and draft."}), 400)
    upload = Upload.query.filter_by(id=upload_id, user_id=store.id).first()
    if upload is None:
        return None, (jsonify({"error": "Upload not found."}), 404)
    if upload.status == "saved":
        return None, (jsonify({"error": "This upload was already saved."}), 409)
    if upload.status != "parsed":
        return None, (jsonify({"error": "This upload couldn't be read, so it can't be saved."}), 409)
    return upload, None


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


@invoice_bp.route("/api/uploads/<int:upload_id>/file")
def download_upload(upload_id):
    """The original file as a download, byte for byte (the Uploads tab's Download button)."""
    store = current_store()
    upload = Upload.query.filter_by(id=upload_id, user_id=store.id).first()
    if upload is None:  # doesn't exist, or belongs to another store
        return jsonify({"error": "Upload not found."}), 404
    # the content type comes from download_name: .csv -> text/csv, .json -> application/json
    return send_file(BytesIO(upload.data), as_attachment=True,
                     download_name=upload.original_filename)
