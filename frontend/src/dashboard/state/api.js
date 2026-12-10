import { apiFetch } from '../../shared/http.js'

/*
 * Every endpoint the Dashboard calls. Nothing else in dashboard/ makes requests.
 * All requests need a logged-in session; a 401 sends the app back to the login page (shared/http.js).
 *
 * POST /api/agent/chat
 *   body:    { message: string, session_id: string | null }
 *   returns: text/event-stream, one `data: {json}\n\n` message per event, in this order:
 *              { type: 'session', session_id }                 always first
 *              { type: 'tool_call', id, name, args }           each time the model calls a tool
 *              { type: 'tool_result', id, name, response }     when that tool returns (same id)
 *              { type: 'reply', text }                         the final answer
 *              { type: 'error', message }                      the agent failed mid-stream
 *   errors:  400 empty message · 404 unknown session · 502 agent failed   -> JSON { error }
 *            (these come back before any streaming, as normal JSON responses)
 *
 * GET /api/agent/sessions
 *   returns: { chats: [{ id, title }] }            this store's chats, most recently active first
 *                                                  (title = the chat's first message, up to 40 chars)
 *
 * GET /api/agent/sessions/<id>
 *   returns: { session_id, events: [{ id, author: 'user' | '<agent name>', parts: [
 *              { type: 'text', text }
 *            | { type: 'tool_call', id, name, args }
 *            | { type: 'tool_result', id, name, response } ] }] }   same ids as the live stream
 *   errors:  404 -> { error }
 *
 * DELETE /api/agent/sessions/<id>
 *   returns: 204, no body
 *   errors:  404 -> { error }
 */

// fetch + one error shape: Error(message) with .status (0 = backend unreachable)
async function call(path, options) {
  let res
  try {
    res = await apiFetch(path, options)
  } catch {
    throw Object.assign(new Error(`Can't reach the backend (${path}).`), { status: 0 })
  }
  if (!res.ok) {
    // error responses are always plain JSON: { error }
    const data = await res.json().catch(() => ({}))
    throw Object.assign(new Error(data.error || res.statusText), { status: res.status })
  }
  return res
}

// fetch + JSON
async function request(path, options) {
  const res = await call(path, options)
  return res.json().catch(() => ({}))
}

// Streams one message. Calls onEvent(event) for each SSE message as it arrives; resolves when
// the stream ends. Network chunks can split or bundle messages, so text is buffered until a
// complete message (ending in a blank line) is available.
export async function sendMessage(message, sessionId, onEvent) {
  const res = await call('/api/agent/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  })

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += value
    let end
    while ((end = buffer.indexOf('\n\n')) !== -1) {
      const sse = buffer.slice(0, end)
      buffer = buffer.slice(end + 2) // keep the unfinished tail for the next chunk
      if (sse.startsWith('data: ')) onEvent(JSON.parse(sse.slice(6)))
    }
  }
}

export async function listChats() {
  const data = await request('/api/agent/sessions')
  return data.chats || []
}

export async function getSession(id) {
  const data = await request(`/api/agent/sessions/${encodeURIComponent(id)}`)
  return data.events || []
}

export function deleteSession(id) {
  return request(`/api/agent/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' })
}
