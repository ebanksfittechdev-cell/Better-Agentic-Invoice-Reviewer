import { PlusIcon, TrashIcon } from './icons.jsx'

// Right-hand chat history sidebar
export default function Chats({
  chats, // [{ id, title }], already sorted by the backend: most recently active first
  activeId,
  loading,
  error,
  disabled,
  onNewChat,
  onOpen,
  onDelete,
  onClose,
}) {
  return (
    <aside className="chats" aria-label="Chat history">
      <header className="chats-header">
        <h2 className="chats-title">Chats</h2>
        <button type="button" className="chats-close" onClick={onClose} aria-label="Close chat history">
          ×
        </button>
      </header>

      <button type="button" className="chats-new" onClick={onNewChat} disabled={disabled}>
        <PlusIcon />
        New chat
      </button>

      <div className="chats-body">
        {error && <p className="chats-state chats-error">{error}</p>}

        {!error && loading && chats.length === 0 && (
          <div className="chats-loading">
            <span className="skeleton" />
            <span className="skeleton" />
            <span className="skeleton" />
          </div>
        )}

        {!error && !loading && chats.length === 0 && <p className="chats-state">No chats yet</p>}

        {chats.length > 0 && (
          <ul className="chats-list">
            {chats.map((chat) => (
              <li key={chat.id} className="chats-row">
                <button
                  type="button"
                  className={`chats-item${chat.id === activeId ? ' is-active' : ''}`}
                  onClick={() => onOpen(chat.id)}
                  disabled={disabled}
                  title={chat.title}
                >
                  {chat.title}
                </button>
                <button
                  type="button"
                  className="chats-delete"
                  onClick={() => onDelete(chat.id)}
                  disabled={disabled}
                  aria-label={`Delete "${chat.title}"`}
                  title="Delete chat"
                >
                  <TrashIcon />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </aside>
  )
}
