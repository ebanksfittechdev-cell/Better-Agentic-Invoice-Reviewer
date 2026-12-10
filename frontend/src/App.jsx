import { useState } from 'react'
import './App.css'
import Navbar from './navbar/navbar.jsx'
import Chatbox from './dashboard/chatbox.jsx'
import Vendors from './vendors/vendors.jsx'
import Invoices from './invoices/invoices.jsx'
import Uploads from './uploads/uploads.jsx'
import Login from './login/login.jsx'
import useAuth from './login/state/useAuth.js'

function App() {
  const { user, checking, setUser, logout } = useAuth()
  const [activeTab, setActiveTab] = useState('Dashboard')

  // Gate: nothing but the login page until the backend confirms a session.
  // (Display only. The real protection is the backend returning 401 without one.)
  if (checking) return null // a moment on load while GET /api/auth/me answers
  if (!user) return <Login onLoggedIn={setUser} />

  function renderPage() {
    if (activeTab === 'Dashboard') return <Chatbox />
    if (activeTab === 'Invoices') return <Invoices />
    if (activeTab === 'Vendors') return <Vendors />
    if (activeTab === 'Uploads') return <Uploads />
  }

  return (
    <>
      <Navbar active={activeTab} onSelect={setActiveTab} user={user} onLogout={logout} />
      <main className="content">{renderPage()}</main>
    </>
  )
}

export default App
