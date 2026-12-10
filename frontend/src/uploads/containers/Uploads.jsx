import FileModal from '../components/FileModal.jsx'
import UploadTable from '../components/UploadTable.jsx'
import useUploads from '../state/useUploads.js'
import '../../shared/ui.css'
import '../../invoices/styles/invoices.css' // .btn, .modal-wide, .modal-error
import '../styles/uploads.css'

// Every file ever uploaded, exactly as received: the record to fall back on.
// All state lives in useUploads; this file lays the page out and wires props.
function Uploads() {
  const { uploads, listError, selected, detail, detailError, openUpload, closeUpload } = useUploads()

  return (
    <section className="page">
      <header className="page-header">
        <h1 className="page-title">
          Uploads
          {uploads && <span className="count-badge">{uploads.length}</span>}
        </h1>
        <p className="page-subtitle">Every invoice file you've uploaded, kept exactly as it was sent.</p>
      </header>

      {listError ? (
        <div className="state-card state-error">{listError}</div>
      ) : !uploads ? (
        <div className="modal-loading">
          <span className="skeleton" />
          <span className="skeleton" />
          <span className="skeleton" />
        </div>
      ) : uploads.length === 0 ? (
        <div className="state-card">No uploads yet. Use the + on the Invoices tab to add one.</div>
      ) : (
        <UploadTable uploads={uploads} onOpen={openUpload} />
      )}

      {selected && (
        <FileModal upload={selected} detail={detail} error={detailError} onClose={closeUpload} />
      )}
    </section>
  )
}

export default Uploads
