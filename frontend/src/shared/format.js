// Same origin: vite.config.js proxies /api to Flask (keeps the session cookie working)
export const API = ''

export function formatMoney(value) {
  return value == null ? '—' : `$${value}`
}

// Dates arrive as "2026-10-20". Format in UTC so they don't shift a day back.
export function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'UTC',
  })
}
