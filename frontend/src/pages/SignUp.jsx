import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validate(form) {
  const errors = {}
  if (!form.full_name.trim()) errors.full_name = 'Name cannot be empty.'
  if (!EMAIL_PATTERN.test(form.email)) errors.email = 'Please enter a valid email address.'
  const strong = form.password.length >= 8 && /[A-Za-z]/.test(form.password) && /\d/.test(form.password)
  if (!strong) errors.password = 'Password must be at least 8 characters long and contain both letters and numbers.'
  if (form.password !== form.confirm_password) errors.confirm_password = 'Passwords do not match.'
  if (!form.privacy_accepted) errors.privacy_accepted = 'Please accept the privacy notice to continue.'
  return errors
}

export default function SignUp() {
  const [form, setForm] = useState({
    full_name: '', email: '', password: '', confirm_password: '',
    privacy_accepted: false, research_consent: false,
  })
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)
  const { saveLogin } = useAuth()
  const navigate = useNavigate()

  function update(event) {
    const { name, type, value, checked } = event.target
    setForm({ ...form, [name]: type === 'checkbox' ? checked : value })
  }

  async function submit(event) {
    event.preventDefault()
    setServerError('')
    const found = validate(form)
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setBusy(true)
    try {
      const data = await api('/auth/signup', { method: 'POST', body: form })
      saveLogin(data)
      navigate('/dashboard')
    } catch (error) {
      setServerError(error.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="page">
      <h1>Create your account</h1>
      <form onSubmit={submit} noValidate>
        <label>Full name
          <input name="full_name" value={form.full_name} onChange={update} />
        </label>
        {errors.full_name && <p className="error">{errors.full_name}</p>}

        <label>Email
          <input name="email" type="email" value={form.email} onChange={update} />
        </label>
        {errors.email && <p className="error">{errors.email}</p>}

        <label>Password
          <input name="password" type="password" value={form.password} onChange={update} />
        </label>
        {errors.password && <p className="error">{errors.password}</p>}

        <label>Confirm password
          <input name="confirm_password" type="password" value={form.confirm_password} onChange={update} />
        </label>
        {errors.confirm_password && <p className="error">{errors.confirm_password}</p>}

        <label className="check">
          <input name="privacy_accepted" type="checkbox" checked={form.privacy_accepted} onChange={update} />
          I accept the privacy notice
        </label>
        {errors.privacy_accepted && <p className="error">{errors.privacy_accepted}</p>}

        <label className="check">
          <input name="research_consent" type="checkbox" checked={form.research_consent} onChange={update} />
          Allow anonymized use of my submissions for research and model evaluation (optional)
        </label>

        {serverError && <p className="error">{serverError}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Creating account...' : 'Create Account'}</button>
      </form>
      <p>Already have an account? <Link to="/login">Log in</Link></p>
    </main>
  )
}