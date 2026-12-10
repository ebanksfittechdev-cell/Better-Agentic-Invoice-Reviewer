// Labeled text input used by both forms. onChange(name, value) updates one field.
export default function Field({ label, name, value, onChange, ...inputProps }) {
  return (
    <label className="auth-field">
      <span className="auth-label">{label}</span>
      <input
        className="auth-input"
        name={name}
        value={value}
        onChange={(event) => onChange(name, event.target.value)}
        required
        {...inputProps}
      />
    </label>
  )
}
