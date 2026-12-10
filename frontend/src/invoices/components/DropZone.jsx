function DropZone({ dragging, onDragChange, onFile }) {
  function handleDrop(event) {
    event.preventDefault()
    onDragChange(false)
    const file = event.dataTransfer.files?.[0]
    if (file) onFile(file)
  }

  return (
    <label
      className={`dropzone${dragging ? ' is-dragging' : ''}`}
      onDragOver={(event) => {
        event.preventDefault() // required, or the browser opens the file instead of dropping it
        onDragChange(true)
      }}
      onDragLeave={() => onDragChange(false)}
      onDrop={handleDrop}
    >
      <input
        type="file"
        accept=".json,.csv,application/json,text/csv"
        className="visually-hidden"
        onChange={(event) => {
          const file = event.target.files?.[0]
          event.target.value = '' // lets the same file be picked again after an error
          if (file) onFile(file)
        }}
      />
      <span className="dropzone-icon" aria-hidden="true">+</span>
      <span className="dropzone-title">Drop an invoice file here, or click to choose one</span>
      <span className="dropzone-sub">JSON or CSV, up to 2 MB, one invoice per file</span>
    </label>
  )
}

export default DropZone
