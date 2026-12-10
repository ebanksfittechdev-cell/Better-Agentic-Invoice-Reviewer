import Field from './Field.jsx'

export default function LoginForm({ fields, onChange, onSubmit, pending, error }) {
  return (
    <form className="auth-form" onSubmit={onSubmit}>
      <Field
        label="Username"
        name="username"
        value={fields.username}
        onChange={onChange}
        autoComplete="username"
        autoFocus
      />
      <Field
        label="Password"
        name="password"
        type="password"
        value={fields.password}
        onChange={onChange}
        autoComplete="current-password"
      />

      {error && (
        <p className="auth-error" role="alert">
          {error}
        </p>
      )}

      <button type="submit" className="auth-submit" disabled={pending}>
        {pending ? 'Logging in…' : 'Log in'}
      </button>
      <p className="auth-hint">Demo store: admin / password</p>
    </form>
  )
}
