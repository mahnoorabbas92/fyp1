import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'

function isStrong(password) {
  return password.length >= 8 && /[A-Za-z]/.test(password) && /\d/.test(password)
}

export default function ResetPassword() {
  const [params] = useSearchParams()
  const token = params.get('token')
  const [form, setForm] = useState({ new_password: '', confirm_password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const { clearLogin } = useAuth()
  const navigate = useNavigate()

  function update(event) {
    setForm({ ...form, [event.target.name]: event.target.value })
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (!isStrong(form.new_password)) {
      setError('Password must be at least 8 characters long and contain both letters and numbers.')
      return
    }
    if (form.new_password !== form.confirm_password) {
      setError('Passwords do not match.')
      return
    }
    setBusy(true)
    try {
      const data = await api('/auth/reset-password', { method: 'POST', body: { token, ...form } })
      clearLogin()
      navigate('/login', { state: { message: data.message } })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!token) {
    return (
      <main className="page">
        <h1>Reset password</h1>
        <p>This reset link is invalid or has expired. Please request a new one.</p>
        <p><Link to="/forgot-password">Request a new link</Link></p>
      </main>
    )
  }

  return (
    <main className="page">
      <h1>Choose a new password</h1>
      <form onSubmit={submit} noValidate>
        <label>New password
          <input name="new_password" type="password" value={form.new_password} onChange={update} />
        </label>
        <label>Confirm new password
          <input name="confirm_password" type="password" value={form.confirm_password} onChange={update} />
        </label>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Saving...' : 'Reset Password'}</button>
      </form>
      <p><Link to="/forgot-password">Request a new link</Link></p>
    </main>
  )
}