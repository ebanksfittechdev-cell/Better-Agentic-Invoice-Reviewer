function ErrorCard({ message, details }) {
  return (
    <div className="state-card state-error upload-error" role="alert">
      <p className="upload-error-title">{message}</p>
      {details.length > 0 && (
        <ul className="upload-error-details">
          {details.map((detail, i) => (
            <li key={i}>{detail}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default ErrorCard
