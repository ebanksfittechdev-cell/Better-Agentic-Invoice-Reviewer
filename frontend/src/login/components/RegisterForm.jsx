import Field from './Field.jsx'

export default function RegisterForm({ fields, onChange, onSubmit, pending, error }) {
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
        autoComplete="new-password"
      />
      <Field
        label="Store name"
        name="store_name"
        value={fields.store_name}
        onChange={onChange}
        autoComplete="organization"
      />

      {error && (
        <p className="auth-error" role="alert">
          {error}
        </p>
      )}

      <button type="submit" className="auth-submit" disabled={pending}>
        {pending ? 'Creating account…' : 'Create account'}
      </button>
    </form>
  )
}
