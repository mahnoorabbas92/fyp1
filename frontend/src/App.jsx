import { Route, Routes } from 'react-router-dom'
import ProtectedRoute from './auth/ProtectedRoute'
import PublicLayout from './components/PublicLayout'
import Account from './pages/Account'
import Ask from './pages/Ask'
import AttemptDetail from './pages/AttemptDetail'
import Dashboard from './pages/Dashboard'
import ForgotPassword from './pages/ForgotPassword'
import History from './pages/History'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Logout from './pages/Logout'
import Problems from './pages/Problems'
import ResetPassword from './pages/ResetPassword'
import SignUp from './pages/SignUp'
import Solve from './pages/Solve'
import Topics from './pages/Topics'
import './App.css'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/signup" element={<PublicLayout><SignUp /></PublicLayout>} />
      <Route path="/login" element={<PublicLayout><Login /></PublicLayout>} />
      <Route path="/logout" element={<PublicLayout><Logout /></PublicLayout>} />
      <Route path="/forgot-password" element={<PublicLayout><ForgotPassword /></PublicLayout>} />
      <Route path="/reset-password" element={<PublicLayout><ResetPassword /></PublicLayout>} />
      <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
      <Route path="/account" element={<ProtectedRoute><Account /></ProtectedRoute>} />
      <Route path="/topics" element={<ProtectedRoute><Topics /></ProtectedRoute>} />
      <Route path="/topics/:topic" element={<ProtectedRoute><Problems /></ProtectedRoute>} />
      <Route path="/ask" element={<ProtectedRoute><Ask /></ProtectedRoute>} />
      <Route path="/history" element={<ProtectedRoute><History /></ProtectedRoute>} />
      <Route path="/history/:attemptId" element={<ProtectedRoute><AttemptDetail /></ProtectedRoute>} />
      <Route path="/solve/:problemId" element={<ProtectedRoute><Solve /></ProtectedRoute>} />
    </Routes>
  )
}