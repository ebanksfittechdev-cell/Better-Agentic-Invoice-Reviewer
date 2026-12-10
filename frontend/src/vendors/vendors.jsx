import { useEffect, useState } from 'react'
import VendorModal from './vendorModal.jsx'
import { apiFetch } from '../shared/http.js'
import '../shared/ui.css'
import './vendors.css'

function Vendors() {
  const [vendors, setVendors] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    apiFetch('/api/vendors')
      .then((res) => {
        if (!res.ok) throw new Error(res.statusText)
        return res.json()
      })
      .then(setVendors)
      .catch(() => setError("Couldn't reach the backend — is python app.py running?"))
      .finally(() => setLoading(false))
  }, [])

  function handleKey(event, vendor) {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      setSelected(vendor)
    }
  }

  return (
    <section className="page">
      <header className="page-header">
        <h1 className="page-title">
          Vendors
          {!loading && !error && <span className="count-badge">{vendors.length}</span>}
        </h1>
        <p className="page-subtitle">Agreements, promotions and notices from each supplier.</p>
      </header>

      {error ? (
        <div className="state-card state-error">{error}</div>
      ) : !loading && vendors.length === 0 ? (
        <div className="state-card">
          No vendors yet — run <code>python seed.py</code>.
        </div>
      ) : (
        <div className="table-card">
          <table className="data-table">
            <thead>
              <tr>
                <th>Vendor</th>
                <th>Account #</th>
                <th>Terms</th>
                <th aria-label="Open" />
              </tr>
            </thead>
            <tbody>
              {loading
                ? [0, 1, 2].map((i) => (
                    <tr key={i} className="skeleton-row">
                      <td colSpan={4}>
                        <span className="skeleton" />
                      </td>
                    </tr>
                  ))
                : vendors.map((vendor) => (
                    <tr
                      key={vendor.id}
                      className="clickable-row"
                      tabIndex={0}
                      onClick={() => setSelected(vendor)}
                      onKeyDown={(event) => handleKey(event, vendor)}
                    >
                      <td className="cell-strong">{vendor.name}</td>
                      <td className="cell-mono">{vendor.account_no || '—'}</td>
                      <td>{vendor.terms ? <span className="pill">{vendor.terms}</span> : '—'}</td>
                      <td className="cell-chevron">›</td>
                    </tr>
                  ))}
            </tbody>
          </table>
        </div>
      )}

      {selected && <VendorModal vendor={selected} onClose={() => setSelected(null)} />}
    </section>
  )
}

export default Vendors
