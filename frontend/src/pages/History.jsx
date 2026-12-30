import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import MathText from '../components/MathText'
import StepPath from '../components/StepPath'
import { STATUS, clock, continueLink } from '../outcomes'

const PAGE_SIZE = 20
const NO_FILTERS = { q: '', topic: '', status: '', date_from: '', date_to: '' }

function query(filters) {
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([key, value]) => { if (value.trim()) params.set(key, value.trim()) })
  const text = params.toString()
  return text ? `/attempts?${text}` : '/attempts'
}

export default function History() {
  const { token, clearLogin } = useAuth()
  const navigate = useNavigate()
  const [filters, setFilters] = useState(NO_FILTERS)
  const [search, setSearch] = useState('')
  const [attempts, setAttempts] = useState(null)
  const [topics, setTopics] = useState([])
  const [hasAny, setHasAny] = useState(null)
  const [page, setPage] = useState(1)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const id = setTimeout(() => setFilters((f) => (f.q === search ? f : { ...f, q: search })), 300)
    return () => clearTimeout(id)
  }, [search])

  useEffect(() => {
    api('/attempts', { token })
      .then((all) => {
        setHasAny(all.length > 0)
        setTopics([...new Set(all.map((a) => a.topic))].sort())
      })
      .catch(() => {})
  }, [token, reload])

  useEffect(() => {
    setError('')
    api(query(filters), { token })
      .then((data) => { setAttempts(data); setPage(1) })
      .catch((err) => {
        if (err.status === 401) { clearLogin(); navigate('/login') } else setError('Your history could not be loaded. Please try again.')
      })
  }, [filters, token, reload])

  const filtered = Object.values(filters).some((v) => v.trim()) || search.trim()
  const pages = Math.max(1, Math.ceil((attempts?.length || 0) / PAGE_SIZE))
  const shown = useMemo(() => (attempts || []).slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE), [attempts, page])

  function setFilter(event) {
    setFilters({ ...filters, [event.target.name]: event.target.value })
  }

  function clearFilters() {
    setSearch('')
    setFilters(NO_FILTERS)
  }

  return (
    <main className="dash">
      <h1>Solution history</h1>
      <p className="muted">Open an attempt to see how you solved it, step by step, with its graph.</p>

      {error && (
        <div className="card">
          <p className="error">{error}</p>
          <button type="button" onClick={() => setReload((n) => n + 1)}>Retry</button>
        </div>
      )}

      {hasAny === false && !error && (
        <div className="card">
          <p>You have no saved attempts yet.</p>
          <Link className="button" to="/topics">Start New Problem</Link>
        </div>
      )}

      {hasAny && (
        <div className="filters history-filters">
          <label className="grow">Search problem
            <input type="search" value={search} onChange={(e) => setSearch(e.target.value)}
              placeholder="e.g. x^3 - 4x" autoComplete="off" spellCheck="false" />
          </label>
          <label>Topic
            <select name="topic" value={filters.topic} onChange={setFilter}>
              <option value="">All topics</option>
              {topics.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </label>
          <label>Outcome
            <select name="status" value={filters.status} onChange={setFilter}>
              <option value="">All outcomes</option>
              <option value="solved">{STATUS.solved}</option>
              <option value="not_solved">{STATUS.not_solved}</option>
              <option value="in_progress">Unfinished</option>
            </select>
          </label>
          <label>From
            <input type="date" name="date_from" value={filters.date_from} max={filters.date_to || undefined} onChange={setFilter} />
          </label>
          <label>To
            <input type="date" name="date_to" value={filters.date_to} min={filters.date_from || undefined} onChange={setFilter} />
          </label>
          {filtered && <button type="button" className="button secondary small-button filters-clear" onClick={clearFilters}>Clear filters</button>}
        </div>
      )}

      {hasAny && !attempts && !error && <p>Loading...</p>}
      {hasAny && attempts && attempts.length === 0 && (
        <p className="muted">No attempts match your filters.</p>
      )}
      {hasAny && attempts && attempts.length > 0 && (
        <p className="muted small">{attempts.length} {attempts.length === 1 ? 'attempt' : 'attempts'}</p>
      )}

      <div className="problem-list">
        {shown.map((a) => (
          <div key={a.id} className="problem-row history-row">
            <span className="problem-number">{a.problem_id < 0 ? 'Own' : `#${a.problem_id}`}</span>
            <Link className="problem-math history-open" to={`/history/${a.id}`}><MathText latex={a.problem_latex} /></Link>
            <span className={`badge status-${a.status}`}>{STATUS[a.status]}</span>
            <span className="history-meta">
              <StepPath path={a.path} />
              <span className="muted small">{a.topic}, {clock(a.active_seconds)} active, {new Date(a.started_at).toLocaleDateString()}</span>
              {a.shared && <span className="badge info">Shared by email</span>}
              <span className="history-actions">
                {a.status === 'in_progress' && <Link className="button small-button" to={continueLink(a)}>Continue</Link>}
                <Link className="button secondary small-button" to={`/history/${a.id}`}>View</Link>
              </span>
            </span>
          </div>
        ))}
      </div>

      {pages > 1 && (
        <nav className="pager" aria-label="History pages">
          <button type="button" className="button secondary small-button" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span className="muted small">Page {page} of {pages}</span>
          <button type="button" className="button secondary small-button" disabled={page === pages} onClick={() => setPage(page + 1)}>Next</button>
        </nav>
      )}
    </main>
  )
}
