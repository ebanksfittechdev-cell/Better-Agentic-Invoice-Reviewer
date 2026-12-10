let nextMessageKey = 1 // React key for message bubbles — NOT a session id

// Display message: { key, kind: 'user' | 'agent' | 'error' | 'tool_call' | 'tool_result', ...fields }
export function makeMessage(kind, fields) {
  return { key: nextMessageKey++, kind, ...fields }
}

// GET /api/agent/sessions/<id> events -> display messages (one per part)
export function eventsToMessages(events = []) {
  const out = []
  for (const event of events) {
    const fromUser = event.author === 'user'
    for (const part of event.parts || []) {
      if (part.type === 'text' && part.text) {
        out.push(makeMessage(fromUser ? 'user' : 'agent', { content: part.text }))
      } else if (part.type === 'tool_call') {
        out.push(makeMessage('tool_call', { name: part.name, args: part.args || {} }))
      } else if (part.type === 'tool_result') {
        out.push(makeMessage('tool_result', { name: part.name, response: part.response }))
      }
    }
  }
  return out
}

// { invoice_number: "INV-10293" } -> 'invoice_number: "INV-10293"'
export function formatArgs(args = {}) {
  return Object.entries(args)
    .map(([key, value]) => `${key}: ${JSON.stringify(value)}`)
    .join(' · ')
}

// One-line description of what a tool returned, e.g. "INV-10293 · 4 lines · 3 issues"
export function summarizeResult(response) {
  if (response == null || typeof response !== 'object') return String(response ?? 'nothing')
  if (response.error) return response.error
  if (Array.isArray(response.invoices)) {
    return `${response.count} ${response.count === 1 ? 'invoice' : 'invoices'}`
  }
  if (response.invoice_number) {
    const lines = response.lines?.length ?? 0
    const issues = response.issues?.length ?? 0
    return `${response.invoice_number} · ${lines} ${lines === 1 ? 'line' : 'lines'} · ${issues} ${
      issues === 1 ? 'issue' : 'issues'
    }`
  }
  const fields = Object.keys(response).length
  return `${fields} ${fields === 1 ? 'field' : 'fields'}`
}
