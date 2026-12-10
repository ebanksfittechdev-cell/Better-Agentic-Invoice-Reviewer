// How each upload status is shown (UploadTable and FileModal).
export const STATUS = {
  saved: { label: 'Saved', className: 'pill-green' },
  parsed: { label: 'Not saved', className: 'pill-amber' }, // read, but never saved as an invoice
  failed: { label: 'Failed', className: 'pill-red' },
  discarded: { label: 'Discarded', className: '' },
}

export function formatSize(bytes) {
  if (bytes == null) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
