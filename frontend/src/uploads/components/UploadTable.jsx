import { uploadFileUrl } from '../../invoices/state/api.js'
import { formatDate } from '../../shared/format.js'
import { STATUS, formatSize } from '../utils/format.js'

// Clicking a row opens that file (onOpen); Download fetches the original.
function UploadTable({ uploads, onOpen }) {
  return (
    <div className="table-card">
      <table className="data-table">
        <thead>
          <tr>
            <th>File</th>
            <th>Uploaded</th>
            <th className="num">Size</th>
            <th>Status</th>
            <th>Invoice #</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {uploads.map((upload) => {
            const status = STATUS[upload.status] || { label: upload.status, className: '' }
            return (
              <tr key={upload.id} className="clickable-row" onClick={() => onOpen(upload)}>
                <td>
                  <span className="cell-strong">{upload.original_filename}</span>
                  {upload.status === 'failed' && upload.error && (
                    <span className="upload-row-error">{upload.error}</span>
                  )}
                </td>
                <td className="cell-nowrap">{formatDate(upload.uploaded_at)}</td>
                <td className="num cell-nowrap">{formatSize(upload.size_bytes)}</td>
                <td>
                  <span className={`pill ${status.className}`}>{status.label}</span>
                </td>
                <td className="cell-mono">{upload.invoice_number || '—'}</td>
                <td className="num">
                  <a
                    className="btn btn-small"
                    href={uploadFileUrl(upload.id)}
                    download
                    onClick={(event) => event.stopPropagation()} // download only; don't open the modal too
                  >
                    Download
                  </a>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export default UploadTable
