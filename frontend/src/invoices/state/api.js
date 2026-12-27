import { apiFetch } from '../../shared/http.js'

/*
 * Every invoice endpoint the frontend calls.
 *
 * GET  /api/invoices                         -> [{ id, vendor_id, invoice_number, invoice_date, total }]
 * GET  /api/vendors                          -> [{ id, name, ... }] (the list shows vendor names)
 * GET  /api/invoices/<id>/review             -> one invoice with its lines and issues
 * POST /api/invoices/upload                  multipart `file` -> { upload_id, draft, errors, warnings }
 * POST /api/invoices/upload/check            JSON { upload_id, draft } -> { errors, warnings } (saves nothing)
 * POST /api/invoices/upload/save             JSON { upload_id, draft } -> 201 { invoice }
 * GET  /api/uploads                          -> [{ id, original_filename, size_bytes, uploaded_at,
 *                                                  status, error, invoice_id, invoice_number }]
 * GET  /api/uploads/<id>                     -> one upload: the same fields, plus `text` (the file as uploaded)
 * GET  /api/uploads/<id>/file               -> the original file (download)
 *
 * Errors are JSON { error, details? }. They're thrown as an Error with .status and .details.
 */
async function request(path, options) {
  const res = await apiFetch(path, options)
  if (res.ok) return res.status === 204 ? null : res.json()

  const body = await res.json().catch(() => ({})) // e.g. a proxy error page isn't JSON
  const err = new Error(body.error || `Request failed (${res.status})`)
  err.status = res.status
  err.details = Array.isArray(body.details) ? body.details : []
  throw err
}

export function listInvoices() {
  return request('/api/invoices')
}

export function listVendors() {
  return request('/api/vendors')
}

export function getInvoiceReview(invoiceId) {
  return request(`/api/invoices/${encodeURIComponent(invoiceId)}/review`)
}

export function parseInvoiceFile(file, signal) {
  const form = new FormData()
  form.append('file', file)
  // no Content-Type header: the browser sets multipart/form-data with its boundary
  return request('/api/invoices/upload', { method: 'POST', body: form, signal })
}

// Runs the rules on the (possibly edited) draft from the preview. Saves nothing.
export function checkInvoiceDraft(uploadId, draft) {
  return request('/api/invoices/upload/check', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ upload_id: uploadId, draft }),
  })
}

// Sends back the draft from the preview, with the user's edits, to be saved as an invoice.
export async function saveInvoiceDraft(uploadId, draft) {
  const data = await request('/api/invoices/upload/save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ upload_id: uploadId, draft }),
  })
  return data.invoice
}

export function listUploads() {
  return request('/api/uploads')
}

// For the upload modal: the list's fields plus `text`, the file's contents exactly as uploaded.
export function getUpload(uploadId) {
  return request(`/api/uploads/${encodeURIComponent(uploadId)}`)
}

export function uploadFileUrl(uploadId) {
  return `/api/uploads/${encodeURIComponent(uploadId)}/file`
}
