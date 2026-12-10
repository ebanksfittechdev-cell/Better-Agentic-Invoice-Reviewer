import { API } from './format.js'

/*
 * Every request to the backend goes through apiFetch. Requests are same-origin (Vite proxies /api),
 * so the Flask-Login session cookie rides along automatically.
 *
 * A 401 from any endpoint means the session is gone. useAuth registers a handler that drops the
 * user, which sends the app back to the login page.
 */
let onUnauthorized = () => {}

export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

export async function apiFetch(path, options) {
  const res = await fetch(`${API}${path}`, options)
  if (res.status === 401) onUnauthorized()
  return res
}
