import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import MathText from '../components/MathText'

const STATUS_LABEL = { new: 'New', attempted: 'Attempted', solved: 'Solved' }

export default function Problems() {
  const { topic } = useParams()
  const { token, clearLogin } = useAuth()
  const navigate = useNavigate()
  const [problems, setProblems] = useState(null)
  const [error, setError] = useState('')
  const [difficulty, setDifficulty] = useState('All')
  const [status, setStatus] = useState('All')

  useEffect(() => {
    api(`/problems?topic=${encodeURIComponent(topic)}`, { token })
      .then(setProblems)
      .catch((err) => {
        if (err.status === 401) {
          clearLogin()
          navigate('/login')
        } else {
          setError('Problems could not be loaded. Please try again.')
        }
      })
  }, [token, topic])

  const shown = (problems || []).filter(
    (p) => (difficulty === 'All' || p.difficulty === difficulty) && (status === 'All' || p.status === status),
  )

  return (
    <main className="dash">
      <p><Link to="/topics">← All topics</Link></p>
      <h1>{topic}</h1>

      <div className="filters">
        <label>Difficulty
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            {['All', 'Easy', 'Medium', 'Hard'].map((d) => <option key={d}>{d}</option>)}
          </select>
        </label>
        <label>Status
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="All">All</option>
            <option value="new">New</option>
            <option value="attempted">Attempted</option>
            <option value="solved">Solved</option>
          </select>
        </label>
      </div>

      {error && <p className="error">{error}</p>}
      {!problems && !error && <p>Loading...</p>}
      {problems && shown.length === 0 && <p className="muted">No problems match these filters.</p>}

      <div className="problem-list">
        {shown.map((p) => (
          <Link key={p.id} className="problem-row" to={`/solve/${p.id}`}>
            <span className="problem-number">#{p.id}</span>
            <span className="problem-math"><MathText latex={p.latex} /></span>
            <span className={`badge ${p.difficulty.toLowerCase()}`}>{p.difficulty}</span>
            <span className="muted small">~{p.estimated_minutes} min</span>
            <span className={`badge status-${p.status}`}>{STATUS_LABEL[p.status]}</span>
          </Link>
        ))}
      </div>
    </main>
  )
}