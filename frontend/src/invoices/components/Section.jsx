function Section({ title, count, empty, children }) {
  return (
    <section className="modal-section">
      <h3 className="section-title">
        {title}
        <span className="count-badge">{count}</span>
      </h3>
      {count === 0 ? <p className="section-empty">{empty}</p> : children}
    </section>
  )
}

export default Section
