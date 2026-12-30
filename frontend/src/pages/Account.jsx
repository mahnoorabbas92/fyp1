import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'

const EMPTY_PASSWORDS = { current_password: '', new_password: '', confirm_password: '' }
const EMPTY_DELETE = { password: '', confirm: '' }

function isStrong(password) {
  return password.length >= 8 && /[A-Za-z]/.test(password) && /\d/.test(password)
}

export default function Account() {
  const { token, saveLogin, clearLogin } = useAuth()
  const navigate = useNavigate()

  const [profile, setProfile] = useState(null)
  const [profileMsg, setProfileMsg] = useState({})
  const [passwords, setPasswords] = useState(EMPTY_PASSWORDS)
  const [passwordMsg, setPasswordMsg] = useState({})
  const [deletion, setDeletion] = useState(EMPTY_DELETE)
  const [deleteMsg, setDeleteMsg] = useState('')
  const [busy, setBusy] = useState('')

  useEffect(() => {
    api('/me', { token })
      .then(setProfile)
      .catch(() => {
        clearLogin()
        navigate('/login')
      })
  }, [token])

  async function saveProfile(event) {
    event.preventDefault()
    setProfileMsg({})
    if (!profile.full_name.trim()) {
      setProfileMsg({ error: 'Name cannot be empty.' })
      return
    }
    setBusy('profile')
    try {
      const updated = await api('/me', {
        method: 'PATCH',
        token,
        body: { full_name: profile.full_name, research_consent: profile.consent_given },
      })
      setProfile(updated)
      saveLogin({ access_token: token, student: updated })
      setProfileMsg({ ok: 'Your changes have been saved.' })
    } catch (err) {
      setProfileMsg({ error: err.message })
    } finally {
      setBusy('')
    }
  }

  function updatePassword(event) {
    setPasswords({ ...passwords, [event.target.name]: event.target.value })
  }

  async function changePassword(event) {
    event.preventDefault()
    setPasswordMsg({})
    if (!passwords.current_password) {
      setPasswordMsg({ error: 'Please enter your current password.' })
      return
    }
    if (!isStrong(passwords.new_password)) {
      setPasswordMsg({ error: 'Password must be at least 8 characters long and contain both letters and numbers.' })
      return
    }
    if (passwords.new_password !== passwords.confirm_password) {
      setPasswordMsg({ error: 'Passwords do not match.' })
      return
    }
    setBusy('password')
    try {
      const data = await api('/me/change-password', { method: 'POST', token, body: passwords })
      saveLogin(data)
      setPasswords(EMPTY_PASSWORDS)
      setPasswordMsg({ ok: 'Password changed successfully.' })
    } catch (err) {
      setPasswordMsg({ error: err.message })
    } finally {
      setBusy('')
    }
  }

  async function deleteAccount(event) {
    event.preventDefault()
    setDeleteMsg('')
    if (!deletion.password) {
      setDeleteMsg('Please enter your password.')
      return
    }
    if (deletion.confirm.trim().toUpperCase() !== 'DELETE') {
      setDeleteMsg('Type DELETE to confirm.')
      return
    }
    setBusy('delete')
    try {
      await api('/me/delete', { method: 'POST', token, body: deletion })
      navigate('/', { replace: true, state: { signedOut: true, notice: 'Your account and all your records have been deleted.' } })
    } catch (err) {
      setDeleteMsg(err.message)
      setBusy('')
    }
  }

  if (!profile) return <main className="page">Loading...</main>

  return (
    <main className="page">
      <h1>Account Settings</h1>

      <form onSubmit={saveProfile} noValidate>
        <h2>Profile</h2>
        <label>Full name
          <input value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} />
        </label>
        <label>Email (cannot be changed)
          <input value={profile.email} disabled />
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={profile.consent_given}
            onChange={(e) => setProfile({ ...profile, consent_given: e.target.checked })}
          />
          Allow anonymized use of my submissions for research and model evaluation
        </label>
        {profileMsg.error && <p className="error">{profileMsg.error}</p>}
        {profileMsg.ok && <p className="success">{profileMsg.ok}</p>}
        <button type="submit" disabled={busy === 'profile'}>
          {busy === 'profile' ? 'Saving...' : 'Save Changes'}
        </button>
      </form>

      <form className="section" onSubmit={changePassword} noValidate>
        <h2>Change Password</h2>
        <label>Current password
          <input name="current_password" type="password" value={passwords.current_password} onChange={updatePassword} />
        </label>
        <label>New password
          <input name="new_password" type="password" value={passwords.new_password} onChange={updatePassword} />
        </label>
        <label>Confirm new password
          <input name="confirm_password" type="password" value={passwords.confirm_password} onChange={updatePassword} />
        </label>
        {passwordMsg.error && <p className="error">{passwordMsg.error}</p>}
        {passwordMsg.ok && <p className="success">{passwordMsg.ok}</p>}
        <button type="submit" disabled={busy === 'password'}>
          {busy === 'password' ? 'Changing...' : 'Change Password'}
        </button>
      </form>

      <form className="section danger-zone" onSubmit={deleteAccount} noValidate>
        <h2>Delete Account</h2>
        <p>This removes your account, solution history, step records and email-share log. It cannot be undone.</p>
        <label>Password
          <input type="password" autoComplete="current-password" value={deletion.password}
            onChange={(e) => setDeletion({ ...deletion, password: e.target.value })} />
        </label>
        <label>Type DELETE to confirm
          <input value={deletion.confirm} onChange={(e) => setDeletion({ ...deletion, confirm: e.target.value })} />
        </label>
        {deleteMsg && <p className="error">{deleteMsg}</p>}
        <button type="submit" className="danger" disabled={busy === 'delete'}>
          {busy === 'delete' ? 'Deleting...' : 'Delete Account'}
        </button>
      </form>
    </main>
  )
}