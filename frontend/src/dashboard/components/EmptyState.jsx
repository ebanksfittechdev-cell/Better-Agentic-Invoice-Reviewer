const SUGGESTIONS = [
  'Review invoice INV-10293',
  'Which invoices have price mismatches?',
  "Summarize Sunrise Foods' recent price changes",
]

// Shown when the open chat has no messages: heading + clickable suggested prompts
export default function EmptyState({ onPick }) {
  return (
    <div className="chat-empty">
      <h1 className="chat-empty-title">What should we review today?</h1>
      <div className="chat-suggestions">
        {SUGGESTIONS.map((text) => (
          <button key={text} type="button" className="chat-suggestion" onClick={() => onPick(text)}>
            {text}
          </button>
        ))}
      </div>
    </div>
  )
}
