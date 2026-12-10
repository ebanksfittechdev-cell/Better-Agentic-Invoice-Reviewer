import { useEffect, useRef } from 'react'
import EmptyState from './EmptyState.jsx'
import Message, { TypingIndicator } from './Message.jsx'

function HistoryLoading() {
  return (
    <div className="chat-messages chat-history-loading" aria-label="Loading chat">
      <span className="skeleton chat-skeleton-right" />
      <span className="skeleton" />
      <span className="skeleton chat-skeleton-short" />
    </div>
  )
}

// What the chat area shows: loading skeleton, empty state, or the message list.
export default function Thread({ messages, pending, loading, onPick }) {
  const bottomRef = useRef(null)

  // keep the newest message in view
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, pending])

  let body
  if (loading) {
    body = <HistoryLoading />
  } else if (messages.length === 0) {
    body = <EmptyState onPick={onPick} />
  } else {
    body = (
      <div className="chat-messages">
        {messages.map((message) => (
          <Message key={message.key} message={message} />
        ))}
        {pending && <TypingIndicator />}
        <div ref={bottomRef} />
      </div>
    )
  }

  return <div className="chat-thread">{body}</div>
}
