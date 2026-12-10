import { useEffect, useRef, useState } from 'react'
import { getUpload, listUploads } from '../../invoices/state/api.js'

// All Uploads state and actions. containers/Uploads.jsx is the only caller.
export default function useUploads() {
  // ---- list ----
  const [uploads, setUploads] = useState(null) // null = still loading
  const [listError, setListError] = useState(null)

  // ---- open upload (file modal) ----
  const [selected, setSelected] = useState(null) // the list row that was clicked
  const [detail, setDetail] = useState(null) // that upload with its file `text`; null while loading
  const [detailError, setDetailError] = useState(null)
  // bumps on every open/close so a slow response can't overwrite a newer upload
  const detailToken = useRef(0)

  useEffect(() => {
    let ignore = false
    listUploads()
      .then((rows) => {
        if (!ignore) setUploads(rows)
      })
      .catch(() => {
        if (!ignore) setListError("Couldn't load your uploads.")
      })
    return () => {
      ignore = true
    }
  }, [])

  async function openUpload(upload) {
    const token = ++detailToken.current
    setSelected(upload)
    setDetail(null)
    setDetailError(null)
    try {
      const data = await getUpload(upload.id)
      if (token === detailToken.current) setDetail(data)
    } catch {
      if (token === detailToken.current) setDetailError("Couldn't load this file.")
    }
  }

  function closeUpload() {
    detailToken.current++ // drop a file still loading
    setSelected(null)
  }

  return {
    // list
    uploads,
    listError,
    // open upload
    selected,
    detail,
    detailError,
    // actions
    openUpload,
    closeUpload,
  }
}
