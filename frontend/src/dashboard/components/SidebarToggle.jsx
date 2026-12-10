import { PanelRightIcon } from './icons.jsx'

// Top-right button that shows / hides the chat history sidebar
export default function SidebarToggle({ open, onClick }) {
  return (
    <button
      type="button"
      className={`chat-sidebar-toggle${open ? ' is-open' : ''}`}
      onClick={onClick}
      aria-label={open ? 'Hide chat history' : 'Show chat history'}
      aria-pressed={open}
      title="Chat history"
    >
      <PanelRightIcon />
    </button>
  )
}
