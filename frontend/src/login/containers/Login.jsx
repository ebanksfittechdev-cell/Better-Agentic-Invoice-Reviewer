import useLogin from '../state/useLogin.js'
import LoginForm from '../components/LoginForm.jsx'
import ModeSwitch from '../components/ModeSwitch.jsx'
import RegisterForm from '../components/RegisterForm.jsx'
import '../styles/index.css'

// The only file that reads login state. Lays out the card and passes props down.
export default function Login({ onLoggedIn }) {
  const l = useLogin(onLoggedIn)
  const Form = l.mode === 'login' ? LoginForm : RegisterForm

  return (
    <div className="auth-page">
      <div className="auth-card">
        <header className="auth-brand">
          <span className="auth-logo">IR</span>
          <h1 className="auth-title">Invoice Reviewer</h1>
        </header>
        <p className="auth-subtitle">
          {l.mode === 'login' ? 'Log in to your store' : 'Create a store account'}
        </p>

        <ModeSwitch mode={l.mode} onChange={l.switchMode} disabled={l.pending} />

        <Form
          fields={l.fields}
          onChange={l.setField}
          onSubmit={l.submit}
          pending={l.pending}
          error={l.error}
        />
      </div>
    </div>
  )
}
