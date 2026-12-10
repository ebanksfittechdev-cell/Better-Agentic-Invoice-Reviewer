import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

const PLUGINS = [remarkGfm] // tables, strikethrough, task lists

// Renders the agent's Markdown as real elements. Raw HTML in the text is ignored.
export default function Markdown({ text }) {
  return (
    <div className="markdown">
      <ReactMarkdown remarkPlugins={PLUGINS}>{text}</ReactMarkdown>
    </div>
  )
}
