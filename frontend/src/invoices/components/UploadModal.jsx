import { useEffect } from 'react'
import DropZone from './DropZone.jsx'
import ErrorCard from './ErrorCard.jsx'
import UploadPreview from './UploadPreview.jsx'

// "+" on the Invoices tab: pick a file -> the backend parses it -> review -> save.
// `upload` is the upload state from useInvoices; every button calls back into it.
function UploadModal({ upload, dragging, onDragChange, onFile, onSave, onCancelParse, onReset, onClose }) {
  const { status } = upload

  useEffect(() => {
    function onKey(event) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  const reviewing = status === 'preview' || status === 'saving'

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className={`modal ${reviewing ? 'modal-wide' : ''}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby="upload-modal-title"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="modal-header">
          <div>
            <h2 id="upload-modal-title" className="modal-title">
              {reviewing ? 'Review invoice' : 'Upload invoice'}
            </h2>
            {upload.fileName && <p className="upload-file-name">{upload.fileName}</p>}
          </div>
          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            disabled={status === 'saving'}
            aria-label="Close"
          >
            ×
          </button>
        </header>

        <div className="modal-body upload-body">
          {status === 'idle' && <DropZone dragging={dragging} onDragChange={onDragChange} onFile={onFile} />}

          {status === 'parsing' && (
            <div className="upload-parsing" role="status">
              <span className="upload-spinner" aria-hidden="true" />
              <p>Reading your file… this can take up to 30 seconds.</p>
            </div>
          )}

          {status === 'error' && <ErrorCard message={upload.error} details={upload.details} />}

          {reviewing && (
            <>
              {upload.error && <ErrorCard message={upload.error} details={upload.details} />}
              <UploadPreview draft={upload.draft} warnings={upload.warnings} />
            </>
          )}
        </div>

        {status === 'parsing' && (
          <footer className="modal-footer">
            <span className="footer-hint">Nothing is saved yet.</span>
            <button type="button" className="btn" onClick={onCancelParse}>
              Cancel
            </button>
          </footer>
        )}

        {status === 'error' && (
          <footer className="modal-footer">
            <span />
            <button type="button" className="btn btn-primary" onClick={onReset}>
              Try another file
            </button>
          </footer>
        )}

        {reviewing && (
          <footer className="modal-footer">
            <span className="footer-hint">Check the numbers against the file. Nothing is saved until you click Save.</span>
            <div className="footer-actions">
              <button type="button" className="btn" onClick={onClose} disabled={status === 'saving'}>
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={onSave}
                disabled={status === 'saving'}
              >
                {status === 'saving' ? 'Saving…' : 'Save invoice'}
              </button>
            </div>
          </footer>
        )}
      </div>
    </div>
  )
}

export default UploadModal
