import { useRef, useState } from 'react'
import { deleteSession, getSession, listChats, sendMessage } from './api.js'
import { eventsToMessages, makeMessage } from '../utils/messages.js'

// All Dashboard state and actions. containers/Dashboard.jsx is the only caller.
export default function useDashboard() {
  // ---- chat list (right sidebar) ----
  const [chats, setChats] = useState([]) // [{ id, title }], most recently active first
  const [listLoading, setListLoading] = useState(false)
  const [listError, setListError] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  // ---- open chat ----
  const [activeId, setActiveId] = useState(null) // session id of the open chat; null = new chat
  const [messages, setMessages] = useState([]) // display-only, never sent to the backend
  const [loadingHistory, setLoadingHistory] = useState(false)
  const [pending, setPending] = useState(false) // waiting for the agent's reply
  const [input, setInput] = useState('') // composer text

  // bumps on every chat switch so a slow history response can't overwrite a newer chat
  const openToken = useRef(0)

  const addMessage = (message) => setMessages((current) => [...current, message])

  async function send(text = input) {
    const content = text.trim()
    if (!content || pending || loadingHistory) return
    setInput('')
    addMessage(makeMessage('user', { content }))
    setPending(true)
    try {
      // each event shows up the moment the backend streams it
      await sendMessage(content, activeId, (event) => {
        switch (event.type) {
          case 'session': {
            const id = event.session_id
            // first message of a new chat: the backend just created this session
            if (id !== activeId) setActiveId(id)
            // the chat you just spoke in moves to the top. It keeps its title; a brand-new chat
            // isn't in the list yet, so it's named from this message (same rule as the backend).
            setChats((current) => [
              {
                id,
                title:
                  current.find((c) => c.id === id)?.title ??
                  content.split(/\s+/).join(' ').slice(0, 40),
              },
              ...current.filter((c) => c.id !== id),
            ])
            break
          }
          case 'tool_call':
            addMessage(makeMessage('tool_call', { name: event.name, args: event.args || {} }))
            break
          case 'tool_result':
            addMessage(makeMessage('tool_result', { name: event.name, response: event.response }))
            break
          case 'reply':
            addMessage(makeMessage('agent', { content: event.text }))
            break
          case 'error':
            addMessage(makeMessage('error', { content: event.message }))
            break
        }
      })
    } catch (err) {
      if (err.status === 404) setActiveId(null) // session gone: next message starts a new one
      addMessage(makeMessage('error', { content: err.message }))
    } finally {
      setPending(false)
    }
  }

  async function openChat(id) {
    if (pending || id === activeId) return
    const token = ++openToken.current
    setActiveId(id)
    setMessages([])
    setLoadingHistory(true)
    try {
      const events = await getSession(id)
      if (token === openToken.current) setMessages(eventsToMessages(events))
    } catch (err) {
      if (token === openToken.current) {
        setMessages([makeMessage('error', { content: `Couldn't load this chat — ${err.message}` })])
      }
    } finally {
      if (token === openToken.current) setLoadingHistory(false)
    }
  }

  function newChat() {
    if (pending) return
    openToken.current++ // drop any history still loading
    setActiveId(null)
    setMessages([])
    setLoadingHistory(false)
  }

  async function deleteChat(id) {
    if (pending) return
    if (!window.confirm("Delete this chat? This can't be undone.")) return
    try {
      await deleteSession(id)
    } catch (err) {
      // 404 = already gone on the server, so drop it here too
      if (err.status !== 404) {
        setListError(`Couldn't delete chat — ${err.message}`)
        return
      }
    }
    setChats((current) => current.filter((c) => c.id !== id))
    if (id === activeId) newChat() // deleted the open chat: start an empty one
  }

  async function reloadChats() {
    setListLoading(true)
    setListError(null)
    try {
      setChats(await listChats()) // server list (titles + order) replaces ours — no merge
    } catch {
      setListError("Couldn't load past chats.") // keep the current list
    } finally {
      setListLoading(false)
    }
  }

  function toggleSidebar() {
    const opening = !sidebarOpen
    setSidebarOpen(opening)
    if (opening) reloadChats()
  }

  return {
    // chat list
    chats,
    listLoading,
    listError,
    sidebarOpen,
    // open chat
    activeId,
    messages,
    loadingHistory,
    pending,
    input,
    // actions
    setInput,
    send,
    openChat,
    newChat,
    deleteChat,
    toggleSidebar,
  }
}
