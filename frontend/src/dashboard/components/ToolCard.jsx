import { CheckIcon, CrossIcon, WrenchIcon } from './icons.jsx'
import { formatArgs, summarizeResult } from '../utils/messages.js'

// Blue card: the agent called a tool
export function ToolCall({ name, args }) {
  const argText = formatArgs(args)
  return (
    <div className="tool-card tool-call">
      <div className="tool-head">
        <WrenchIcon />
        <span>
          Called <strong>{name}</strong>
        </span>
        {argText && <code className="tool-args">{argText}</code>}
      </div>
    </div>
  )
}

// Green card (red if the tool returned an error): what the tool returned
export function ToolResult({ name, response }) {
  const failed = Boolean(response && response.error)
  return (
    <div className={`tool-card ${failed ? 'tool-failed' : 'tool-result'}`}>
      <div className="tool-head">
        {failed ? <CrossIcon /> : <CheckIcon />}
        <span>
          <strong>{name}</strong> {failed ? 'failed' : 'returned'}
        </span>
        <span className="tool-summary">{summarizeResult(response)}</span>
      </div>
      <details className="tool-raw">
        <summary>View raw result</summary>
        <pre>{JSON.stringify(response, null, 2)}</pre>
      </details>
    </div>
  )
}
