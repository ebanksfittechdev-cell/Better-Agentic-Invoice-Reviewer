import { useEffect, useRef } from 'react'
import { SendIcon } from './icons.jsx'

const MAX_TEXTAREA_HEIGHT = 200 // px, roughly 8 lines

// Message input at the bottom: auto-growing textarea + send button
export default function Composer({ value, onChange, onSend, disabled }) {
  const textareaRef = useRef(null)
  const canSend = value.trim().length > 0 && !disabled

  // grow the textarea with its content, up to a max height
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, MAX_TEXTAREA_HEIGHT)}px`
  }, [value])

  function handleKeyDown(event) {
    // Enter sends, Shift+Enter makes a new line
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      if (canSend) onSend()
    }
  }

  return (
    <div className="chat-composer-wrap">
      <div className="chat-composer">
        <textarea
          ref={textareaRef}
          className="chat-input"
          rows={1}
          placeholder="Message the invoice agent…"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          aria-label="Message the invoice agent"
        />
        <button
          type="button"
          className="chat-send"
          onClick={onSend}
          disabled={!canSend}
          aria-label="Send message"
        >
          <SendIcon />
        </button>
      </div>
      <p className="chat-hint">The agent can make mistakes. Check flagged invoices before approving.</p>
    </div>
  )
}
