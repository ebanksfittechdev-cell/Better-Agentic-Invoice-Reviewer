import { useEffect, useState } from 'react'
import { setUnauthorizedHandler } from '../../shared/http.js'
import { getMe, logout as logoutRequest } from './api.js'

// Who's logged in, for App.jsx. user = { id, username, store_name } or null.
export default function useAuth() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(true) // true until we know whether a session exists

  useEffect(() => {
    // any 401 from any endpoint means the session is gone: back to the login page
    setUnauthorizedHandler(() => setUser(null))

    // on page load, ask the backend whose session cookie this is (survives refreshes)
    getMe()
      .then((me) => setUser(me || null))
      .catch(() => setUser(null))
      .finally(() => setChecking(false))
  }, [])

  async function logout() {
    await logoutRequest().catch(() => {}) // drop the local user even if the request fails
    setUser(null)
  }

  return { user, checking, setUser, logout }
}
