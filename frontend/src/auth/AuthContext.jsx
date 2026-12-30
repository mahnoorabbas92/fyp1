import { createContext, useContext, useState } from 'react'
import { currentToken, resetSession } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('token'))
  const [student, setStudent] = useState(() => {
    const saved = localStorage.getItem('student')
    return saved ? JSON.parse(saved) : null
  })

  function saveLogin(data) {
    const accessToken = currentToken(data.access_token)
    resetSession()
    localStorage.setItem('token', accessToken)
    localStorage.setItem('student', JSON.stringify(data.student))
    setToken(accessToken)
    setStudent(data.student)
  }

  function clearLogin() {
    resetSession()
    localStorage.removeItem('token')
    localStorage.removeItem('student')
    setToken(null)
    setStudent(null)
  }

  return (
    <AuthContext.Provider value={{ token, student, saveLogin, clearLogin }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}