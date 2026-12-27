import useInvoices from '../state/useInvoices.js'
import InvoiceModal from '../components/InvoiceModal.jsx'
import InvoiceTable from '../components/InvoiceTable.jsx'
import UploadModal from '../components/UploadModal.jsx'
import '../../shared/ui.css'
import '../styles/invoices.css'

// The only file that reads Invoices state. Lays out the components and passes props down.
export default function Invoices() {
  const inv = useInvoices()

  return (
    <section className="page">
      <header className="page-header">
        <h1 className="page-title">
          Invoices
          <button
            type="button"
            className="upload-btn"
            onClick={inv.openUpload}
            aria-label="Upload invoice"
            title="Upload invoice (JSON or CSV)"
          >
            +
          </button>
        </h1>
      </header>

      {inv.listError ? (
        <div className="state-card state-error">{inv.listError}</div>
      ) : (
        <InvoiceTable invoices={inv.invoices} vendorNames={inv.vendorNames} onOpen={inv.openInvoice} />
      )}

      {inv.selected && (
        <InvoiceModal
          invoice={inv.selected}
          detail={inv.review}
          error={inv.reviewError}
          onClose={inv.closeInvoice}
        />
      )}

      {inv.uploadOpen && (
        <UploadModal
          upload={inv.upload}
          dragging={inv.dragging}
          onDragChange={inv.setDragging}
          onFile={inv.pickFile}
          onEdit={inv.editDraft}
          onSave={inv.confirmUpload}
          onCancelParse={inv.cancelParse}
          onReset={inv.resetUpload}
          onClose={inv.closeUpload}
        />
      )}
    </section>
  )
}
