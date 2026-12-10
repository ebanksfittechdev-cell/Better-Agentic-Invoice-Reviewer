export const MAX_UPLOAD_BYTES = 2 * 1024 * 1024 // keep in step with the backend's limit
const ALLOWED_EXTENSIONS = ['.json', '.csv']

// Quick feedback only. The backend checks the file again.
export function checkFile(file) {
  const name = file.name.toLowerCase()
  if (!ALLOWED_EXTENSIONS.some((ext) => name.endsWith(ext))) {
    return 'Only .json and .csv files can be uploaded.'
  }
  if (file.size === 0) return 'That file is empty.'
  if (file.size > MAX_UPLOAD_BYTES) return 'That file is over 2 MB.'
  return null
}
