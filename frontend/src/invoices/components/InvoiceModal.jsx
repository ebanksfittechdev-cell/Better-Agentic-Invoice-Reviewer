import { useEffect } from 'react'
import { formatDate, formatMoney } from '../../shared/format.js'
import { ISSUE_LABELS, formatStatus, issueValues } from '../utils/issues.js'
import Section from './Section.jsx'
import SummaryCard from './SummaryCard.jsx'

// One invoice's review. `detail` is null while it loads; useInvoices fetches it.
function InvoiceModal({ invoice, detail, error, onClose }) {
  useEffect(() => {
    function onKey(event) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const issueCount = detail ? detail.issues.length : 0
  const totalOff = detail?.issues.some((i) => i.type === 'total_mismatch')

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal modal-wide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="invoice-modal-title"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="modal-header">
          <div>
            <h2 id="invoice-modal-title" className="modal-title">
              {detail && (
                <>
                  {detail.vendor}
                  <span className="title-sep">·</span>
                </>
              )}
              {invoice.invoice_number}
            </h2>
            <div className="modal-meta">
              <span className="pill">{formatDate(invoice.invoice_date)}</span>
              {detail && (
                <span className={`pill line-type ${detail.status === 'approved' ? 'pill-green' : ''}`}>
                  {formatStatus(detail.status)}
                </span>
              )}
            </div>
          </div>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </header>

        <div className="modal-body">
          {error ? (
            <div className="state-card state-error modal-error">{error}</div>
          ) : !detail ? (
            <div className="modal-loading">
              <span className="skeleton" />
              <span className="skeleton" />
              <span className="skeleton" />
            </div>
          ) : (
            <>
              <div className="summary-cards">
                <SummaryCard label="Invoice total" value={formatMoney(detail.total)} />
                <SummaryCard
                  label="Lines add up to"
                  value={formatMoney(detail.computed_total)}
                  warn={totalOff}
                  note={`Off by ${formatMoney(detail.total_variance)}`}
                />
                <SummaryCard
                  label="Amount at risk"
                  value={formatMoney(detail.amount_at_risk)}
                  warn={issueCount > 0}
                  note={`${issueCount} ${issueCount === 1 ? 'issue' : 'issues'}`}
                />
              </div>

              <Section title="Line items" count={detail.lines.length} empty="No lines on this invoice.">
                <div className="table-card">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Item</th>
                        <th>Description</th>
                        <th className="num">Qty</th>
                        <th>Unit</th>
                        <th className="num">Billed</th>
                        <th className="num">Agreed</th>
                        <th className="num">Line total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.lines.flatMap((line) => {
                        const flagged = line.issue_types.length > 0
                        const priceOff = line.issue_types.includes('price_mismatch')
                        const mathOff = line.issue_types.includes('math_error')
                        const rows = [
                          <tr key={line.id} className={flagged ? 'line-flag-open' : ''}>
                            <td className="cell-mono">{line.item_code || '—'}</td>
                            <td>
                              {line.description}
                              {line.line_type !== 'item' && (
                                <span className="pill line-type">{line.line_type}</span>
                              )}
                            </td>
                            <td className="num">{line.quantity ?? '—'}</td>
                            <td>{line.unit || '—'}</td>
                            <td className={`num ${priceOff ? 'text-red' : ''}`}>
                              {formatMoney(line.unit_price)}
                            </td>
                            <td className="num">
                              {line.agreed_cost ? formatMoney(line.agreed_cost) : <span className="muted">—</span>}
                            </td>
                            <td className={`num cell-strong ${mathOff ? 'text-red' : ''}`}>
                              {formatMoney(line.line_total)}
                            </td>
                          </tr>,
                        ]
                        if (line.handwritten_note) {
                          rows.push(
                            <tr key={`${line.id}-note`} className="note-row">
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
              </Section>

              <Section
                title="Issues"
                count={issueCount}
                empty="No issues found — invoice matches the agreement."
              >
                <ul className="flag-list">
                  {detail.issues.map((issue) => (
                    <li key={`${issue.type}-${issue.line_id ?? 'invoice'}`} className="flag-card flag-open">
                      <div className="flag-top">
                        <div className="flag-what">
                          <span className="flag-type">{ISSUE_LABELS[issue.type] || issue.type}</span>
                          {issue.item_code && <span className="pill pill-mono">{issue.item_code}</span>}
                          <span className="flag-values">{issueValues(issue)}</span>
                        </div>
                        <span className="flag-amount">{formatMoney(issue.amount)}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              </Section>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

export default InvoiceModal
