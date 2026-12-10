function SummaryCard({ label, value, warn, note }) {
  return (
    <div className={`summary-card ${warn ? 'summary-warn' : ''}`}>
      <span className="summary-label">{label}</span>
      <span className="summary-value">{value}</span>
      {warn && note && <span className="summary-note">{note}</span>}
    </div>
  )
}

export default SummaryCard
