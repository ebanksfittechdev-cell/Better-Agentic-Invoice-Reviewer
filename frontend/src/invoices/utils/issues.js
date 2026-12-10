import { formatMoney } from '../../shared/format.js'

export const ISSUE_LABELS = {
  price_mismatch: 'Price mismatch',
  missing_allowance: 'Missing allowance',
  pack_size_mismatch: 'Pack size mismatch',
  math_error: 'Math error',
  total_mismatch: 'Total mismatch',
}

// What the two numbers on each issue mean, per issue type
export function issueValues(issue) {
  const e = formatMoney(issue.expected_value)
  const a = formatMoney(issue.actual_value)
  switch (issue.type) {
    case 'price_mismatch':
      return `Agreed ${e} → Billed ${a}`
    case 'missing_allowance':
      return `Owed ${e} · Given ${a}`
    case 'math_error':
      return `Qty × price = ${e} · Printed ${a}`
    case 'total_mismatch':
      return `Lines add up to ${e} · Printed total ${a}`
    case 'pack_size_mismatch':
      return 'Billed in a different unit than agreed'
    default:
      return null
  }
}

export function formatStatus(status) {
  return status ? status.replace(/_/g, ' ') : '—'
}
