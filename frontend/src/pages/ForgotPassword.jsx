import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (!email.trim()) {
      setError('Please enter your email address.')
      return
    }
    setBusy(true)
    try {
      const data = await api('/auth/forgot-password', { method: 'POST', body: { email } })
      setMessage(data.message)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="page">
      <h1>Forgot password</h1>
      {message ? (
        <div className="notice">
          {message} The link expires in 30 minutes. If you can't find it, check your spam folder.
        </div>
      ) : (
        <form onSubmit={submit} noValidate>
          <p className="muted">Enter your email and we will send you a link to choose a new password.</p>
          <label>Email
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit" disabled={busy}>{busy ? 'Sending...' : 'Send Reset Link'}</button>
        </form>
      )}
      <p><Link to="/login">Back to log in</Link></p>
    </main>
  )
}