import { formatDate, formatMoney } from '../../shared/format.js'

function InvoiceTable({ invoices, vendorNames, onOpen }) {
  return (
    <div className="table-card">
      <table className="data-table">
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Invoice #</th>
            <th>Date</th>
            <th className="num">Total</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((invoice) => (
            <tr key={invoice.id} className="clickable-row" onClick={() => onOpen(invoice)}>
              <td className="cell-strong">{vendorNames[invoice.vendor_id] || '—'}</td>
              <td className="cell-mono">{invoice.invoice_number}</td>
              <td className="cell-nowrap">{formatDate(invoice.invoice_date)}</td>
              <td className="num">{formatMoney(invoice.total)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default InvoiceTable
