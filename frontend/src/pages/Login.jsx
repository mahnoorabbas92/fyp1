import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const { saveLogin } = useAuth()
  const navigate = useNavigate()
  const notice = useLocation().state?.message

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (!email || !password) {
      setError('Please enter your email and password.')
      return
    }
    setBusy(true)
    try {
      const data = await api('/auth/login', { method: 'POST', body: { email, password } })
      saveLogin(data)
      navigate('/dashboard')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="page">
      <h1>Log in</h1>
      {notice && <div className="notice">{notice}</div>}
      <form onSubmit={submit} noValidate>
        <label>Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <Link className="forgot" to="/forgot-password">Forgot password?</Link>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Logging in...' : 'Log In'}</button>
      </form>
      <p>New here? <Link to="/signup">Create an account</Link></p>
    </main>
  )
}