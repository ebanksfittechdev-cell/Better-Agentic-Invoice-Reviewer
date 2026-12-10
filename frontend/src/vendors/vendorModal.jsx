import { useEffect, useState } from 'react'
import { formatDate, formatMoney } from '../shared/format.js'
import { apiFetch } from '../shared/http.js'

function Section({ title, count, empty, children }) {
  return (
    <section className="modal-section">
      <h3 className="section-title">
        {title}
        <span className="count-badge">{count}</span>
      </h3>
      {count === 0 ? <p className="section-empty">{empty}</p> : children}
    </section>
  )
}

function VendorModal({ vendor, onClose }) {
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let ignore = false
    setDetail(null)
    setError(null)

    apiFetch(`/api/vendors/${vendor.id}`)
      .then((res) => {
        if (!res.ok) throw new Error(res.statusText)
        return res.json()
      })
      .then((data) => {
        if (!ignore) setDetail(data)
      })
      .catch(() => {
        if (!ignore) setError("Couldn't load this vendor's details.")
      })

    return () => {
      ignore = true
    }
  }, [vendor.id])

  useEffect(() => {
    function onKey(event) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="vendor-modal-title"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="modal-header">
          <div>
            <h2 id="vendor-modal-title" className="modal-title">{vendor.name}</h2>
            <div className="modal-meta">
              {vendor.account_no && <span className="pill pill-mono">{vendor.account_no}</span>}
              {vendor.terms && <span className="pill">{vendor.terms}</span>}
            </div>
          </div>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </header>

        <div className="modal-body">
          {error ? (
            <div className="state-card state-error">{error}</div>
          ) : !detail ? (
            <div className="modal-loading">
              <span className="skeleton" />
              <span className="skeleton" />
              <span className="skeleton" />
            </div>
          ) : (
            <>
              <Section title="Agreed costs" count={detail.agreed_costs.length} empty="No agreed costs on file.">
                <div className="table-card">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Item</th>
                        <th>Description</th>
                        <th>Unit</th>
                        <th className="num">Pack</th>
                        <th className="num">Cost</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.agreed_costs.map((c) => (
                        <tr key={c.id}>
                          <td className="cell-mono">{c.item_code}</td>
                          <td>{c.description}</td>
                          <td>{c.unit}</td>
                          <td className="num">{c.pack_size ?? '—'}</td>
                          <td className="num cell-strong">{formatMoney(c.cost)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Section>

              <Section title="Promotions" count={detail.promotions.length} empty="No promotions on file.">
                <div className="table-card">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Item</th>
                        <th>Description</th>
                        <th className="num">Allowance / case</th>
                        <th>Dates</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.promotions.map((p) => (
                        <tr key={p.id}>
                          <td className="cell-mono">{p.item_code}</td>
                          <td>{p.description}</td>
                          <td className="num cell-strong">{formatMoney(p.allowance_per_case)}</td>
                          <td className="cell-nowrap">
                            {formatDate(p.start_date)} – {formatDate(p.end_date)}
                          </td>
                          <td>
                            <span className={`pill ${p.is_active ? 'pill-green' : ''}`}>
                              {p.is_active ? 'Active' : 'Inactive'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Section>

              <Section title="Notices" count={detail.notices.length} empty="No notices from this vendor.">
                <ul className="notice-list">
                  {detail.notices.map((n) => (
                    <li key={n.id} className="notice-card">
                      <span className="notice-date">{formatDate(n.notice_date)}</span>
                      <p className="notice-subject">{n.subject}</p>
                      <p className="notice-body">{n.body}</p>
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

export default VendorModal
