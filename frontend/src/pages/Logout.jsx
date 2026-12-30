import { useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'

export default function Logout() {
  const { token, clearLogin } = useAuth()
  const [done, setDone] = useState(false)

  useEffect(() => {
    api('/auth/logout', { method: 'POST', token })
      .catch(() => {})
      .finally(() => {
        clearLogin()
        setDone(true)
      })
  }, [])

  if (!done) return <main className="page">Logging out...</main>
  return <Navigate to="/" replace />
}