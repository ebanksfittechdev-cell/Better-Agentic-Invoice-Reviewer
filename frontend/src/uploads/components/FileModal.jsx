import { useEffect } from 'react'
import { formatDate } from '../../shared/format.js'
import { STATUS, formatSize } from '../utils/format.js'

// One upload, with the file exactly as it was sent. `detail` is null while it loads; useUploads fetches it.
function FileModal({ upload, detail, error, onClose }) {
  useEffect(() => {
    function onKey(event) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const status = STATUS[upload.status] || { label: upload.status, className: '' }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal modal-wide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="file-modal-title"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="modal-header">
          <div>
            <h2 id="file-modal-title" className="modal-title">
              {upload.original_filename}
            </h2>
            <div className="modal-meta">
              <span className={`pill ${status.className}`}>{status.label}</span>
              <span className="pill">{formatDate(upload.uploaded_at)}</span>
              <span className="pill">{formatSize(upload.size_bytes)}</span>
              {upload.invoice_number && <span className="pill pill-mono">{upload.invoice_number}</span>}
            </div>
          </div>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </header>

        <div className="modal-body">
          {upload.status === 'failed' && upload.error && (
            <div className="state-card state-error modal-error">{upload.error}</div>
          )}
          {error ? (
            <div className="state-card state-error modal-error">{error}</div>
          ) : !detail ? (
            <div className="modal-loading">
              <span className="skeleton" />
              <span className="skeleton" />
              <span className="skeleton" />
            </div>
          ) : (
            <pre className="file-text">{detail.text}</pre>
          )}
        </div>
      </div>
    </div>
  )
}

export default FileModal
