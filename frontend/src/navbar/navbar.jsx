import './navbar.css'

const icons = {
  newChat: (
    <path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" />
  ),
  Dashboard: (
    <>
      <rect x="3" y="3" width="7" height="9" rx="1.5" />
      <rect x="14" y="3" width="7" height="5" rx="1.5" />
      <rect x="14" y="12" width="7" height="9" rx="1.5" />
      <rect x="3" y="16" width="7" height="5" rx="1.5" />
    </>
  ),
  Invoices: (
    <>
      <path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9Z" />
      <path d="M14 3v6h6M8 13h8M8 17h5" />
    </>
  ),
  Vendors: (
    <>
      <path d="M3 9 5 4h14l2 5" />
      <path d="M4 9v11h16V9M3 9h18" />
      <path d="M9 20v-6h6v6" />
    </>
  ),
  Uploads: (
    <>
      <path d="M12 15V3M7 8l5-5 5 5" />
      <path d="M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5" />
    </>
  ),
  logout: (
    <>
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <path d="M16 17l5-5-5-5M21 12H9" />
    </>
  ),
}

function Icon({ name }) {
  return (
    <svg
      className="navbar-icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {icons[name]}
    </svg>
  )
}

const sections = ['Dashboard', 'Invoices', 'Vendors', 'Uploads']

function Navbar({ active, onSelect, user, onLogout }) {
  const storeName = user.store_name || user.username
  return (
    <nav className="navbar">
      <div className="navbar-brand">
        <span className="navbar-logo">IR</span>
        <span className="navbar-title">Invoice Reviewer</span>
      </div>

      <button
        type="button"
        className="navbar-item navbar-new-chat"
        onClick={() => onSelect('Dashboard')}
      >
        <Icon name="newChat" />
        New chat
      </button>

      <p className="navbar-label">Workspace</p>
      <ul className="navbar-links">
        {sections.map((section) => (
          <li key={section}>
            <button
              type="button"
              className={`navbar-item${active === section ? ' is-active' : ''}`}
              onClick={() => onSelect(section)}
            >
              <Icon name={section} />
              {section}
            </button>
          </li>
        ))}
      </ul>

      <div className="navbar-footer">
        <span className="navbar-avatar">{storeName.charAt(0).toUpperCase()}</span>
        <div className="navbar-store">
          <span className="navbar-store-name">{storeName}</span>
          <span className="navbar-store-sub">{user.username}</span>
        </div>
        <button
          type="button"
          className="navbar-logout"
          onClick={onLogout}
          aria-label="Log out"
          title="Log out"
        >
          <Icon name="logout" />
        </button>
      </div>
    </nav>
  )
}

export default Navbar
