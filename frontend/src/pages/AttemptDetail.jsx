import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import GraphChart from '../components/GraphChart'
import ErrorRelation from '../components/ErrorRelation'
import MathText from '../components/MathText'
import ShareForm from '../components/ShareForm'
import SolutionPath from '../components/SolutionPath'
import { continueLink, outcomeOf, retryLink } from '../outcomes'

export default function AttemptDetail() {
  const { attemptId } = useParams()
  const { token, clearLogin } = useAuth()
  const navigate = useNavigate()
  const [attempt, setAttempt] = useState(null)
  const [graph, setGraph] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api(`/attempts/${attemptId}`, { token })
      .then((data) => {
        setAttempt(data)
        if (data.status !== 'in_progress') api(`/attempts/${attemptId}/graph`, { token }).then(setGraph).catch(() => setGraph({ failed: true }))
      })
      .catch((err) => {
        if (err.status === 401) { clearLogin(); navigate('/login') } else setError(err.message)
      })
  }, [attemptId, token])

  if (error) return <main className="solve"><p className="error">{error}</p><p><Link to="/history">← History</Link></p></main>
  if (!attempt) return <main className="solve"><p>Loading...</p></main>

  const finished = attempt.status !== 'in_progress'

  return (
    <main className="solve">
      <p><Link to="/history">← History</Link></p>
      <section className="card">
        <div className="solve-meta">
          <span className="muted">{attempt.problem_id < 0 ? 'Your own question' : `Problem #${attempt.problem_id}, ${attempt.topic}`}</span>
          {attempt.shared && <span className="badge info">Shared by email</span>}
        </div>
        <MathText latex={attempt.problem_latex} block />
        {finished && attempt.correct_answer_latex && <p>Answer: dy/dx = <MathText latex={attempt.correct_answer_latex} /></p>}
        <div className="row-left">
          {!finished && <Link className="button" to={continueLink(attempt)}>Continue Attempt</Link>}
          <Link className={`button${finished ? '' : ' secondary'}`} to={retryLink(attempt)}>Retry Problem</Link>
        </div>
      </section>

      <section className="card">
        <h2>How you solved it</h2>
        <SolutionPath steps={attempt.steps} status={attempt.status} activeSeconds={attempt.active_seconds} />
      </section>

      <section className="card">
        <h2>Your steps</h2>
        {attempt.steps.length === 0 && <p className="muted">No steps were recorded for this attempt.</p>}
        <ol className="steps">
          {attempt.steps.map((s) => {
            const o = outcomeOf(s.outcome)
            return (
              <li key={s.position} className={`step ${s.outcome}`}>
                <div className="step-head">
                  <span className="step-number">{s.kind === 'final_answer' ? 'Ans' : s.position}</span>
                  <span className="step-math"><MathText latex={s.latex} /></span>
                  <span className={`outcome ${s.outcome}`}>{o.icon} {o.label}</span>
                </div>
                <ErrorRelation relation={s.role} />
                {s.error_title && <p className="step-message"><strong>Likely mistake: {s.error_title}.</strong> {s.explanation}</p>}
              </li>
            )
          })}
        </ol>
      </section>

      {finished && graph && (
        <section className="card">
          <h2>Function and derivative</h2>
          <GraphChart data={graph} />
        </section>
      )}

      {finished && (
        <section className="card">
          <h2>Share</h2>
          <p className="muted small">Optional. Your teacher receives your steps, feedback and graph by email.</p>
          <ShareForm attemptId={attempt.id} />
        </section>
      )}
    </main>
  )
}
