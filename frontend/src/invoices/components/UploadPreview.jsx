import { formatDate, formatMoney } from '../../shared/format.js'

// The draft the backend read from the uploaded file, shown before anything is saved.
function UploadPreview({ draft, warnings }) {
  return (
    <>
      <div className="modal-meta upload-summary">
        <span className="pill pill-mono">{draft.invoice_number}</span>
        <span className="pill">{draft.vendor_name || 'Unknown vendor'}</span>
        <span className="pill">{formatDate(draft.invoice_date)}</span>
        <span className="pill">Total {formatMoney(draft.total)}</span>
      </div>

      {warnings.length > 0 && (
        <ul className="upload-warnings">
          {warnings.map((warning, i) => (
            <li key={i}>{warning}</li>
          ))}
        </ul>
      )}

      <section className="modal-section">
        <h3 className="section-title">
          Line items
          <span className="count-badge">{draft.lines.length}</span>
        </h3>
        <div className="table-card">
          <table className="data-table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Description</th>
                <th className="num">Qty</th>
                <th>Unit</th>
                <th className="num">Unit price</th>
                <th className="num">Line total</th>
              </tr>
            </thead>
            <tbody>
              {draft.lines.flatMap((line, i) => {
                const rows = [
                  <tr key={i}>
                    <td className="cell-mono">{line.item_code || '—'}</td>
                    <td>
                      {line.description || '—'}
                      {line.line_type && line.line_type !== 'item' && (
                        <span className="pill line-type">{line.line_type}</span>
                      )}
                    </td>
                    <td className="num">{line.quantity ?? '—'}</td>
                    <td>{line.unit || '—'}</td>
                    <td className="num">{formatMoney(line.unit_price)}</td>
                    <td className="num cell-strong">{formatMoney(line.line_total)}</td>
                  </tr>,
                ]
                if (line.handwritten_note) {
                  rows.push(
                    <tr key={`${i}-note`} className="note-row">
                      <td />
                      <td colSpan={5} className="note-cell">
                        Note: “{line.handwritten_note}”
                      </td>
                    </tr>,
                  )
                }
                return rows
              })}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}

export default UploadPreview
