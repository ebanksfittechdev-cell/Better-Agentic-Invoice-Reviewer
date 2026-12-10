import { useEffect, useState } from 'react'
import { listUploads, uploadFileUrl } from '../invoices/state/api.js'
import { formatDate } from '../shared/format.js'
import '../shared/ui.css'
import '../invoices/styles/invoices.css' // .btn
import './uploads.css'

const STATUS = {
  saved: { label: 'Saved', className: 'pill-green' },
  parsed: { label: 'Not saved', className: 'pill-amber' }, // read, but never saved as an invoice
  failed: { label: 'Failed', className: 'pill-red' },
  discarded: { label: 'Discarded', className: '' },
}

function formatSize(bytes) {
  if (bytes == null) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

// Every file ever uploaded, exactly as received: the record to fall back on.
function Uploads() {
  const [uploads, setUploads] = useState(null) // null = still loading
  const [error, setError] = useState(null)

  useEffect(() => {
    let ignore = false
    listUploads()
      .then((rows) => {
        if (!ignore) setUploads(rows)
      })
      .catch(() => {
        if (!ignore) setError("Couldn't load your uploads.")
      })
    return () => {
      ignore = true
    }
  }, [])

  return (
    <section className="page">
      <header className="page-header">
        <h1 className="page-title">
          Uploads
          {uploads && <span className="count-badge">{uploads.length}</span>}
        </h1>
        <p className="page-subtitle">Every invoice file you've uploaded, kept exactly as it was sent.</p>
      </header>

      {error ? (
        <div className="state-card state-error">{error}</div>
      ) : !uploads ? (
        <div className="modal-loading">
          <span className="skeleton" />
          <span className="skeleton" />
          <span className="skeleton" />
        </div>
      ) : uploads.length === 0 ? (
        <div className="state-card">No uploads yet. Use the + on the Invoices tab to add one.</div>
      ) : (
        <div className="table-card">
          <table className="data-table">
            <thead>
              <tr>
                <th>File</th>
                <th>Uploaded</th>
                <th className="num">Size</th>
                <th>Status</th>
                <th>Invoice #</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {uploads.map((upload) => {
                const status = STATUS[upload.status] || { label: upload.status, className: '' }
                return (
                  <tr key={upload.id}>
                    <td>
                      <span className="cell-strong">{upload.original_filename}</span>
                      {upload.status === 'failed' && upload.error && (
                        <span className="upload-row-error">{upload.error}</span>
                      )}
                    </td>
                    <td className="cell-nowrap">{formatDate(upload.uploaded_at)}</td>
                    <td className="num cell-nowrap">{formatSize(upload.size_bytes)}</td>
                    <td>
                      <span className={`pill ${status.className}`}>{status.label}</span>
                    </td>
                    <td className="cell-mono">{upload.invoice_number || '—'}</td>
                    <td className="num">
                      <a className="btn btn-small" href={uploadFileUrl(upload.id)} download>
                        Download
                      </a>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export default Uploads
