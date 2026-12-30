import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'

export default function Topics() {
  const { token, clearLogin } = useAuth()
  const navigate = useNavigate()
  const [topics, setTopics] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/topics', { token })
      .then(setTopics)
      .catch((err) => {
        if (err.status === 401) {
          clearLogin()
          navigate('/login')
        } else {
          setError('Topics could not be loaded. Please try again.')
        }
      })
  }, [token])

  return (
    <main className="dash">
      <h1>Practice</h1>
      <p className="muted">Choose a topic. More topics are added as the project grows.</p>
      {error && <p className="error">{error}</p>}
      {!topics && !error && <p>Loading...</p>}
      <div className="topic-grid">
        {topics?.map((t) => (
          <Link key={t.name} className="topic-card" to={`/topics/${encodeURIComponent(t.name)}`}>
            <h2>{t.name}</h2>
            <p className="muted">{t.problem_count} problems · {t.solved_count} solved</p>
            <span className="badge info">Step feedback: maths checks + trained model</span>
          </Link>
        ))}
      </div>
    </main>
  )
}