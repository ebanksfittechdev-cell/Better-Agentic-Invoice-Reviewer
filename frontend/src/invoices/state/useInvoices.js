import { useEffect, useRef, useState } from 'react'
import { checkFile } from '../utils/uploadFile.js'
import { getInvoiceReview, listInvoices, listVendors, parseInvoiceFile, saveInvoiceDraft } from './api.js'

/*
 * One upload, step by step:
 *   idle -> parsing -> preview -> saving -> (saved: the modal closes, the new invoice opens)
 *   any step can end in error; resetUpload() goes back to idle.
 * Nothing is written to the invoice tables until confirmUpload().
 */
const IDLE = { status: 'idle', uploadId: null, draft: null, warnings: [], error: null, details: [] }

// All Invoices state and actions. containers/Invoices.jsx is the only caller.
export default function useInvoices() {
  // ---- invoice list ----
  const [invoices, setInvoices] = useState([])
  const [vendorNames, setVendorNames] = useState({}) // { vendor_id: name }
  const [listError, setListError] = useState(null)

  // ---- open invoice (review modal) ----
  const [selected, setSelected] = useState(null) // the list row that was clicked
  const [review, setReview] = useState(null) // its full review; null while loading
  const [reviewError, setReviewError] = useState(null)
  // bumps on every open/close so a slow review response can't overwrite a newer invoice
  const reviewToken = useRef(0)

  // ---- upload modal ----
  const [uploadOpen, setUploadOpen] = useState(false)
  const [upload, setUpload] = useState(IDLE)
  const [dragging, setDragging] = useState(false) // a file is being dragged over the drop zone
  const abortRef = useRef(null) // the parse request in flight, so it can be cancelled

  // ---- list ----
  // vendors are reloaded too: saving an upload can create a new vendor
  function loadList() {
    return Promise.all([listInvoices(), listVendors()])
      .then(([invoiceRows, vendors]) => {
        setInvoices(invoiceRows)
        setVendorNames(Object.fromEntries(vendors.map((v) => [v.id, v.name])))
        setListError(null)
      })
      .catch(() => setListError("Couldn't reach the backend — is python app.py running?"))
  }

  // ---- review modal ----
  async function openInvoice(invoice) {
    const token = ++reviewToken.current
    setSelected(invoice)
    setReview(null)
    setReviewError(null)
    try {
      const data = await getInvoiceReview(invoice.id)
      if (token === reviewToken.current) setReview(data)
    } catch {
      if (token === reviewToken.current) setReviewError("Couldn't load this invoice's review.")
    }
  }

  function closeInvoice() {
    reviewToken.current++ // drop a review still loading
    setSelected(null)
  }

  // ---- upload modal ----
  function openUpload() {
    setUpload(IDLE) // every open starts at the drop zone
    setDragging(false)
    setUploadOpen(true)
  }

  // Leaving mid-way never saves anything. A parse in flight is stopped; a previewed upload just
  // stays "parsed" (= read, never saved) on the server. openUpload() resets on the next open.
  function closeUpload() {
    if (upload.status === 'saving') return // let the save finish
    if (upload.status === 'parsing') cancelParse()
    setUploadOpen(false)
  }

  async function pickFile(file) {
    const problem = checkFile(file)
    if (problem) {
      setUpload({ ...IDLE, status: 'error', error: problem })
      return
    }

    const controller = new AbortController()
    abortRef.current = controller
    setUpload({ ...IDLE, status: 'parsing', fileName: file.name })
    try {
      const data = await parseInvoiceFile(file, controller.signal)
      setUpload({
        ...IDLE,
        status: 'preview',
        fileName: file.name,
        uploadId: data.upload_id,
        draft: data.draft,
        warnings: data.warnings || [],
      })
    } catch (err) {
      if (err.name === 'AbortError') return // cancelParse() already reset the state
      setUpload({ ...IDLE, status: 'error', fileName: file.name, error: err.message, details: err.details || [] })
    } finally {
      if (abortRef.current === controller) abortRef.current = null
    }
  }

  // Send the previewed draft back to be saved as an invoice, then open its review.
  // A failure stays on the preview.
  async function confirmUpload() {
    setUpload((s) => ({ ...s, status: 'saving', error: null, details: [] }))
    try {
      const invoice = await saveInvoiceDraft(upload.uploadId, upload.draft)
      setUploadOpen(false)
      loadList()
      openInvoice(invoice)
    } catch (err) {
      setUpload((s) => ({ ...s, status: 'preview', error: err.message, details: err.details || [] }))
    }
  }

  function cancelParse() {
    abortRef.current?.abort()
    abortRef.current = null
    setUpload(IDLE)
  }

  function resetUpload() {
    setUpload(IDLE)
  }

  // load the list when the page opens
  useEffect(() => {
    loadList()
  }, [])

  // the page unmounted mid-parse: stop waiting for the server
  useEffect(() => () => abortRef.current?.abort(), [])

  return {
    // list
    invoices,
    vendorNames,
    listError,
    // review modal
    selected,
    review,
    reviewError,
    // upload modal
    uploadOpen,
    upload,
    dragging,
    // actions
    openInvoice,
    closeInvoice,
    openUpload,
    closeUpload,
    pickFile,
    confirmUpload,
    cancelParse,
    resetUpload,
    setDragging,
  }
}
