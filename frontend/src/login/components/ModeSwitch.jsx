const MODES = [
  { value: 'login', label: 'Log in' },
  { value: 'register', label: 'Register' },
]

// Segmented "Log in | Register" toggle above the form
export default function ModeSwitch({ mode, onChange, disabled }) {
  return (
    <div className="auth-switch" role="tablist" aria-label="Log in or register">
      {MODES.map((m) => (
        <button
          key={m.value}
          type="button"
          role="tab"
          aria-selected={mode === m.value}
          className={`auth-switch-option${mode === m.value ? ' is-active' : ''}`}
          onClick={() => onChange(m.value)}
          disabled={disabled}
        >
          {m.label}
        </button>
      ))}
    </div>
  )
}
