// The draft the backend read from the uploaded file, shown before anything is saved.
// Every value can be edited except the handwritten notes (the vendor's own evidence).
// onEdit(key, value, lineIndex): lineIndex is left out for the header fields.
function UploadPreview({ draft, warnings, disabled, onEdit }) {
  const header = (key, label, className = '') => (
    <input
      className={`cell-input pill ${className}`}
      aria-label={label}
      placeholder={label}
      value={draft[key] ?? ''}
      disabled={disabled}
      onChange={(e) => onEdit(key, e.target.value)}
    />
  )

  return (
    <>
      <div className="modal-meta upload-summary">
        {header('invoice_number', 'Invoice number', 'pill-mono')}
        {header('vendor_name', 'Vendor')}
        {header('invoice_date', 'Date (YYYY-MM-DD)')}
        {header('total', 'Total', 'num')}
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
                <th>Type</th>
                <th className="num">Qty</th>
                <th>Unit</th>
                <th className="num">Unit price</th>
                <th className="num">Line total</th>
              </tr>
            </thead>
            <tbody>
              {draft.lines.flatMap((line, i) => {
                const cell = (key, label, className = '') => (
                  <td className={className}>
                    <input
                      className="cell-input"
                      aria-label={label}
                      value={line[key] ?? ''}
                      disabled={disabled}
                      onChange={(e) => onEdit(key, e.target.value, i)}
                    />
                  </td>
                )
                const rows = [
                  <tr key={i}>
                    {cell('item_code', 'Item code', 'cell-mono')}
                    {cell('description', 'Description')}
                    <td>
                      <select
                        className="cell-input"
                        aria-label="Line type"
                        value={line.line_type || 'item'}
                        disabled={disabled}
                        onChange={(e) => onEdit('line_type', e.target.value, i)}
                      >
                        <option value="item">Item</option>
                        <option value="credit">Credit</option>
                        <option value="allowance">Allowance</option>
                      </select>
                    </td>
                    {cell('quantity', 'Quantity', 'num')}
                    {cell('unit', 'Unit')}
                    {cell('unit_price', 'Unit price', 'num')}
                    {cell('line_total', 'Line total', 'num cell-strong')}
                  </tr>,
                ]
                if (line.handwritten_note) {
                  rows.push(
                    <tr key={`${i}-note`} className="note-row">
                      <td />
                      <td colSpan={6} className="note-cell">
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
