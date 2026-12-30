import { useState } from 'react'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'

export default function ShareForm({ attemptId }) {
  const { token } = useAuth()
  const [open, setOpen] = useState(false)
  const [email, setEmail] = useState('')
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [failed, setFailed] = useState(false)

  async function send(event) {
    event.preventDefault()
    setMessage('')
    setFailed(false)
    if (!email.trim()) {
      setFailed(true)
      setMessage('Please enter your teacher’s email address.')
      return
    }
    setBusy(true)
    try {
      const result = await api(`/attempts/${attemptId}/share`, {
        method: 'POST', token, body: { teacher_email: email.trim(), note: note.trim() || null },
      })
      setMessage(result.message)
    } catch (err) {
      setFailed(true)
      setMessage(err.status === 422 ? 'That does not look like a valid email address.' : err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!open) {
    return <button type="button" className="button secondary" onClick={() => setOpen(true)}>Email this to a teacher</button>
  }

  return (
    <form className="step-form share-form" onSubmit={send} noValidate>
      <label>Teacher’s email
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="teacher@university.edu" autoComplete="off" />
      </label>
      <label>Message (optional)
        <textarea value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} rows={3} />
      </label>
      {message && <p className={failed ? 'error' : 'success'}>{message}</p>}
      <div className="row-left">
        <button type="submit" disabled={busy}>{busy ? 'Sending...' : 'Send email'}</button>
        <button type="button" className="button secondary" onClick={() => setOpen(false)}>Close</button>
      </div>
    </form>
  )
}
