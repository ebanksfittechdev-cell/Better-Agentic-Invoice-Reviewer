import { apiFetch } from '../../shared/http.js'

/*
 * Every auth endpoint the app calls. Nothing else in login/ makes requests.
 * The session lives in a Flask-Login cookie; requests are same-origin, so it's sent automatically.
 *
 * user = { id, username, store_name }
 *
 * POST /api/auth/login
 *   body:    { username, password }
 *   returns: { user }                       and sets the session cookie
 *   errors:  400 missing field · 401 wrong username or password   -> { error }
 *
 * POST /api/auth/register
 *   body:    { username, password, store_name }
 *   returns: 201 { user }                   and logs the new store in
 *   errors:  400 missing field · 409 username taken               -> { error }
 *
 * GET /api/auth/me
 *   returns: { user }                       whoever the session cookie belongs to
 *   errors:  401 not logged in
 *
 * POST /api/auth/logout
 *   returns: 204, no body                   clears the session
 */

// fetch + JSON + one error shape: Error(message) with .status (0 = backend unreachable)
async function request(path, options) {
  let res
  try {
    res = await apiFetch(path, options)
  } catch {
    throw Object.assign(new Error(`Can't reach the backend (${path}).`), { status: 0 })
  }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw Object.assign(new Error(data.error || res.statusText), { status: res.status })
  return data
}

function post(body) {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

export async function login(username, password) {
  const data = await request('/api/auth/login', post({ username, password }))
  return data.user
}

export async function register(username, password, storeName) {
  const data = await request('/api/auth/register', post({ username, password, store_name: storeName }))
  return data.user
}

export async function getMe() {
  const data = await request('/api/auth/me')
  return data.user
}

export async function logout() {
  await request('/api/auth/logout', { method: 'POST' })
}
