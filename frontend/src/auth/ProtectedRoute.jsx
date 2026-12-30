import { Navigate } from 'react-router-dom'
import NavBar from '../components/NavBar'
import { useAuth } from './AuthContext'

export default function ProtectedRoute({ children }) {
  const { token } = useAuth()
  if (!token) return <Navigate to="/login" replace />
  return (
    <>
      <NavBar />
      {children}
    </>
  )
}