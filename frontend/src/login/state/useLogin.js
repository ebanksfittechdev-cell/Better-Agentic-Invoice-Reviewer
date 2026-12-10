import { useState } from 'react'
import { login, register } from './api.js'

const EMPTY_FIELDS = { username: '', password: '', store_name: '' }

// Login page state and actions. containers/Login.jsx is the only caller.
export default function useLogin(onLoggedIn) {
  const [mode, setMode] = useState('login') // 'login' | 'register'
  const [fields, setFields] = useState(EMPTY_FIELDS)
  const [pending, setPending] = useState(false) // waiting on the backend
  const [error, setError] = useState(null)

  const setField = (name, value) => setFields((current) => ({ ...current, [name]: value }))

  function switchMode(next) {
    if (pending || next === mode) return
    setMode(next)
    setError(null)
    setField('password', '') // keep the username, never carry a password across forms
  }

  async function submit(event) {
    event.preventDefault()
    if (pending) return
    setPending(true)
    setError(null)
    try {
      const username = fields.username.trim()
      const user =
        mode === 'login'
          ? await login(username, fields.password)
          : await register(username, fields.password, fields.store_name.trim())
      onLoggedIn(user) // App swaps the login page for the dashboard
    } catch (err) {
      setError(err.message)
    } finally {
      setPending(false)
    }
  }

  return { mode, fields, pending, error, setField, switchMode, submit }
}
