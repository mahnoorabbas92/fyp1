import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import BarChart from '../components/BarChart'
import MathText from '../components/MathText'
import ProgressChart from '../components/ProgressChart'
import StepPath from '../components/StepPath'
import { STATUS, clock, minutes, continueLink } from '../outcomes'

function Tile({ label, value, note, small }) {
  return (
    <div className="tile">
      <p className="tile-label">{label}</p>
      <p className={small ? 'tile-value small' : 'tile-value'}>{value}</p>
      {note && <p className="tile-note">{note}</p>}
    </div>
  )
}

export default function Dashboard() {
  const { token, student, clearLogin } = useAuth()
  const navigate = useNavigate()
  const [summary, setSummary] = useState(null)
  const [failed, setFailed] = useState(false)
  const [analytics, setAnalytics] = useState(null)
  const [attempts, setAttempts] = useState(null)

  function load() {
    setFailed(false)
    api('/dashboard/summary', { token })
      .then(setSummary)
      .catch((err) => {
        if (err.status === 401) {
          clearLogin()
          navigate('/login')
        } else {
          setFailed(true)
        }
      })
  }

  useEffect(load, [token])
  useEffect(() => {
    api('/analytics/summary', { token }).then(setAnalytics).catch(() => {})
    api('/attempts', { token }).then(setAttempts).catch(() => {})
  }, [token])

  const firstName = student?.full_name?.split(' ')[0] || ''
  const rate = summary?.success_rate
  const recent = (attempts || []).slice(0, 6)
  const unfinished = (attempts || []).filter((a) => a.status === 'in_progress').slice(0, 3)
  const notCounted = analytics ? analytics.carried_forward_steps + analytics.unclear_steps : 0

  return (
    <main className="dash">
      <h1>Welcome, {firstName}</h1>
      <p className="muted">Here is how your differentiation practice is going.</p>

      {failed && (
        <div className="card">
          <p>Your progress summary could not be loaded.</p>
          <button onClick={load}>Try again</button>
        </div>
      )}

      {!failed && !summary && <p>Loading...</p>}

      {unfinished.length > 0 && (
        <section className="card">
          <h2>Pick up where you left off</h2>
          <ul className="recent">
            {unfinished.map((a) => (
              <li key={a.id} className="recent-row unfinished-row">
                <span className="recent-math"><MathText latex={a.problem_latex} /></span>
                <span className="muted small">{a.step_count} {a.step_count === 1 ? 'step' : 'steps'}, {clock(a.active_seconds)}</span>
                <Link className="button secondary small-button" to={continueLink(a)}>Continue</Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {summary && !summary.has_data && (
        <div className="card empty">
          <h2>Start your first problem</h2>
          <p className="muted">Solve a problem and your progress charts appear here.</p>
          <div className="row-left">
            <Link className="button" to="/topics">Start New Problem</Link>
            <Link className="button secondary" to="/ask">Write your own question</Link>
          </div>
        </div>
      )}

      {summary && summary.has_data && (
        <>
          <div className="tiles">
            <Tile label="Problems attempted" value={summary.problems_attempted} />
            <Tile label="Problems solved" value={summary.problems_solved} />
            <Tile
              label="Success rate"
              value={rate.insufficient_evidence ? 'Insufficient evidence' : `${rate.percent}%`}
              small={rate.insufficient_evidence}
              note={`${rate.solved} of ${rate.attempted} solved`}
            />
            <Tile label="Practice time" value={minutes(summary.practice_seconds)} />
          </div>

          {attempts && attempts.length > 0 && (
            <section className="card">
              <h2>Step accuracy by attempt</h2>
              <p className="muted small">The share of your checked steps that were correct in each attempt.</p>
              <ProgressChart attempts={attempts} />
            </section>
          )}

          {recent.length > 0 && (
            <section className="card">
              <div className="card-head">
                <h2>How you solved your recent problems</h2>
                <Link to="/history">All history</Link>
              </div>
              <p className="muted small">Each circle is a step you checked and each square is an answer you submitted.</p>
              <ul className="recent">
                {recent.map((a) => (
                  <li key={a.id}>
                    <Link className="recent-row" to={`/history/${a.id}`}>
                      <span className="recent-math"><MathText latex={a.problem_latex} /></span>
                      <StepPath path={a.path} />
                      <span className={`badge status-${a.status}`}>{STATUS[a.status]}</span>
                      <span className="recent-time">{clock(a.active_seconds)}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {analytics && (
            <div className="split">
              <section className="card">
                <h2>Where you lose marks</h2>
                <p className="muted small">
                  {analytics.mistakes_counted} new mistakes in {analytics.steps_checked} checked steps.
                  {notCounted === 1 && ' 1 more wrong step came after an earlier mistake, so it is not counted again.'}
                  {notCounted > 1 && ` ${notCounted} more wrong steps came after an earlier mistake, so they are not counted again.`}
                </p>
                {analytics.common_errors.length === 0
                  ? <p className="muted">No mistake types found yet.</p>
                  : (
                    <BarChart
                      ariaLabel="Most common mistake types"
                      unit="mistakes"
                      rows={analytics.common_errors.map((e) => ({ label: e.title, value: e.count }))}
                    />
                  )}
                {analytics.insufficient_evidence && (
                  <p className="caution">Insufficient evidence: based on {analytics.attempts_counted} attempt{analytics.attempts_counted === 1 ? '' : 's'}, fewer than 5, so treat these numbers as a rough guide.</p>
                )}
              </section>
              {analytics.by_topic.length > 0 && (
                <section className="card">
                  <h2>Progress by topic</h2>
                  <p className="muted small">Problems solved out of problems attempted.</p>
                  <BarChart
                    ariaLabel="Solved and attempted problems per topic"
                    unit="solved"
                    rows={analytics.by_topic.map((t) => ({ label: t.topic, value: t.solved, total: t.attempted }))}
                  />
                  {analytics.avg_seconds_solved != null && (
                    <p className="muted small">Average active time on a solved problem: {clock(analytics.avg_seconds_solved)}</p>
                  )}
                </section>
              )}
            </div>
          )}

          <div className="card next">
            <p>Ready for the next one?</p>
            <div className="row-left">
              <Link className="button" to="/topics">Start New Problem</Link>
              <Link className="button secondary" to="/ask">Write your own question</Link>
            </div>
          </div>
        </>
      )}
    </main>
  )
}
