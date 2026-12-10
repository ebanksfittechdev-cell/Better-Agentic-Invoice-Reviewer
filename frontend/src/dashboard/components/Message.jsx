import Markdown from './Markdown.jsx'
import { ToolCall, ToolResult } from './ToolCard.jsx'

function AgentAvatar() {
  return (
    <span className="chat-avatar" aria-hidden="true">
      IR
    </span>
  )
}

// message.kind: 'user' | 'agent' | 'error' | 'tool_call' | 'tool_result'
export default function Message({ message }) {
  switch (message.kind) {
    case 'user':
      return (
        <div className="chat-row chat-row-user">
          <div className="chat-bubble">{message.content}</div>
        </div>
      )
    case 'tool_call':
      return <ToolCall name={message.name} args={message.args} />
    case 'tool_result':
      return <ToolResult name={message.name} response={message.response} />
    case 'agent':
      return (
        <div className="chat-row chat-row-agent">
          <AgentAvatar />
          <div className="chat-agent-text">
            <Markdown text={message.content} />
          </div>
        </div>
      )
    default: // 'error' — stays plain text
      return (
        <div className="chat-row chat-row-agent">
          <AgentAvatar />
          <div className="chat-agent-text chat-agent-error">{message.content}</div>
        </div>
      )
  }
}

export function TypingIndicator() {
  return (
    <div className="chat-row chat-row-agent" aria-label="Agent is typing">
      <AgentAvatar />
      <div className="chat-typing">
        <span />
        <span />
        <span />
      </div>
    </div>
  )
}
