import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import GraphChart from '../components/GraphChart'
import ErrorRelation from '../components/ErrorRelation'
import MathText from '../components/MathText'
import ShareForm from '../components/ShareForm'
import SolutionPath from '../components/SolutionPath'
import { clock, outcomeOf } from '../outcomes'

const IDLE_LIMIT = 120

function useActiveTimer(running) {
  const [seconds, setSeconds] = useState(0)
  const lastActivity = useRef(Date.now())

  useEffect(() => {
    const touch = () => { lastActivity.current = Date.now() }
    const events = ['keydown', 'mousedown', 'mousemove', 'touchstart']
    events.forEach((e) => window.addEventListener(e, touch))
    return () => events.forEach((e) => window.removeEventListener(e, touch))
  }, [])

  useEffect(() => {
    if (!running) return undefined
    const id = setInterval(() => {
      const idle = (Date.now() - lastActivity.current) / 1000 > IDLE_LIMIT
      if (document.visibilityState === 'visible' && !idle) setSeconds((s) => s + 1)
    }, 1000)
    return () => clearInterval(id)
  }, [running])

  return [seconds, setSeconds]
}

function StepItem({ number, step }) {
  const outcome = outcomeOf(step.outcome)
  return (
    <li className={`step ${step.outcome}`}>
      <div className="step-head">
        <span className="step-number">{number}</span>
        <span className="step-math"><MathText latex={step.latex} /></span>
        <span className={`outcome ${step.outcome}`}>{outcome.icon} {outcome.label}</span>
      </div>
      <ErrorRelation relation={step.error_relation} />
      <p className="step-message">
        {step.error_title
          ? <><strong>Likely mistake: {step.error_title}.</strong> {step.explanation}</>
          : step.message}
      </p>
      {step.error_title && step.confidence != null && (
        <p className="muted small">Model confidence: {Math.round(step.confidence * 100)}%</p>
      )}
    </li>
  )
}

const RESTORED_MESSAGE = {
  correct: 'Correct.',
  incomplete: 'Correct so far, but not finished yet.',
  incorrect: 'This step does not match the derivative.',
  uncertain: 'Mathlytic could not confirm this step.',
}

function restoredStep(s) {
  const relation = ['first_error', 'propagated_error', 'independent_error', 'follow_on_error'].includes(s.role) ? s.role : null
  return { ...s, error_relation: relation, message: RESTORED_MESSAGE[s.outcome] || RESTORED_MESSAGE.uncertain }
}

export default function Solve() {
  const { problemId } = useParams()
  const [searchParams] = useSearchParams()
  const isCustom = problemId === 'custom'
  const question = searchParams.get('q') || ''
  const resumeId = searchParams.get('attempt')
  const pid = isCustom ? 0 : problemId
  const extra = isCustom ? { question } : {}
  const { token, clearLogin } = useAuth()
  const navigate = useNavigate()

  const [problem, setProblem] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [attemptId, setAttemptId] = useState(null)
  const [steps, setSteps] = useState([])
  const [text, setText] = useState('')
  const [preview, setPreview] = useState(null)
  const [inputError, setInputError] = useState('')
  const [answer, setAnswer] = useState('')
  const [answerResult, setAnswerResult] = useState(null)
  const [finished, setFinished] = useState(null)
  const [busy, setBusy] = useState(false)
  const [example, setExample] = useState(null)
  const [graph, setGraph] = useState(null)
  const [trace, setTrace] = useState(null)
  const [resumeNote, setResumeNote] = useState('')
  const [seconds, setTimer] = useActiveTimer(problem && !finished)
  const previewRequest = useRef(0)

  function handleError(err, setMessage) {
    if (err.status === 401) {
      clearLogin()
      navigate('/login')
    } else {
      setMessage(err.message)
    }
  }

  useEffect(() => {
    const request = isCustom
      ? api('/questions/preview', { method: 'POST', token, body: { question } })
      : api(`/problems/${problemId}`, { token })
    request
      .then((data) => { setProblem(data); if (isCustom) setExample(data.example) })
      .catch((err) => handleError(err, setLoadError))
  }, [problemId, question, token])

  useEffect(() => {
    if (!resumeId) return
    api(`/attempts/${resumeId}`, { token })
      .then((data) => {
        if (data.status !== 'in_progress') {
          navigate(`/history/${data.id}`, { replace: true })
          return
        }
        if (!isCustom && String(data.problem_id) !== String(problemId)) {
          setLoadError('This attempt belongs to a different problem.')
          return
        }
        const earlier = data.steps.filter((s) => s.kind === 'step')
        setAttemptId(data.id)
        setSteps(earlier.map(restoredStep))
        if (earlier.length) setAnswer(earlier[earlier.length - 1].input_text)
        setTimer(data.active_seconds || 0)
        setResumeNote(`Continuing your attempt from ${new Date(data.started_at).toLocaleDateString()}.`)
      })
      .catch((err) => handleError(err, setLoadError))
  }, [resumeId, token])

  useEffect(() => {
    if (isCustom) return
    setExample(null)
    api(`/problems/${problemId}/example`, { token }).then(setExample).catch(() => {})
  }, [problemId, token])

  useEffect(() => {
    if (!finished || !attemptId) return
    api(`/attempts/${attemptId}/graph`, { token }).then(setGraph).catch(() => setGraph({ failed: true }))
    api(`/attempts/${attemptId}`, { token }).then(setTrace).catch(() => {})
  }, [finished, attemptId, token])

  useEffect(() => {
    if (!text.trim()) {
      setPreview(null)
      return undefined
    }
    const id = setTimeout(() => {
      const request = ++previewRequest.current
      api('/math/preview', { method: 'POST', token, body: { text } })
        .then((data) => request === previewRequest.current && setPreview({ latex: data.latex }))
        .catch((err) => request === previewRequest.current && setPreview({ error: err.message }))
    }, 300)
    return () => clearTimeout(id)
  }, [text, token])

  async function checkStep(event) {
    event.preventDefault()
    setInputError('')
    if (!text.trim()) {
      setInputError('Please enter a step before checking.')
      return
    }
    setBusy(true)
    try {
      const result = await api(`/problems/${pid}/check-step`, {
        method: 'POST', token, body: { step: text, attempt_id: attemptId, active_seconds: seconds, ...extra },
      })
      setAttemptId(result.attempt_id)
      setSteps([...steps, result])
      setAnswer(text)
      setText('')
      setPreview(null)
    } catch (err) {
      handleError(err, setInputError)
    } finally {
      setBusy(false)
    }
  }

  async function submitAnswer(event) {
    event.preventDefault()
    setAnswerResult(null)
    if (!answer.trim()) {
      setAnswerResult({ outcome: 'uncertain', message: 'Please enter your final answer.' })
      return
    }
    setBusy(true)
    try {
      const result = await api(`/problems/${pid}/check-answer`, {
        method: 'POST', token, body: { answer, attempt_id: attemptId, active_seconds: seconds, ...extra },
      })
      setAttemptId(result.attempt_id)
      setAnswerResult(result)
      if (result.attempt_status === 'solved') {
        setFinished({ solved: true, answerLatex: result.correct_answer_latex, seconds })
      }
    } catch (err) {
      handleError(err, (message) => setAnswerResult({ outcome: 'uncertain', message }))
    } finally {
      setBusy(false)
    }
  }

  async function giveUp() {
    setBusy(true)
    try {
      const result = await api(`/attempts/${attemptId}/give-up`, {
        method: 'POST', token, body: { active_seconds: seconds },
      })
      setFinished({ solved: false, answerLatex: result.correct_answer_latex, seconds })
    } catch (err) {
      handleError(err, (message) => setAnswerResult({ outcome: 'uncertain', message }))
    } finally {
      setBusy(false)
    }
  }

  function tryAgain() {
    setAttemptId(null)
    setSteps([])
    setText('')
    setAnswer('')
    setAnswerResult(null)
    setFinished(null)
    setGraph(null)
    setTrace(null)
    setResumeNote('')
    setTimer(0)
    if (resumeId) {
      const params = new URLSearchParams(searchParams)
      params.delete('attempt')
      navigate(`/solve/${problemId}${params.toString() ? `?${params}` : ''}`, { replace: true })
    }
  }

  if (loadError) return <main className="solve"><p className="error">{loadError}</p></main>
  if (!problem) return <main className="solve"><p>Loading...</p></main>

  const backLink = isCustom ? '/ask' : `/topics/${encodeURIComponent(problem.topic)}`

  return (
    <main className="solve">
      <p><Link to={backLink}>← {isCustom ? 'Write another question' : problem.topic}</Link></p>

      <section className="card">
        <div className="solve-meta">
          <span className="muted">{isCustom ? 'Your question' : `Problem #${problem.id}`}</span>
          {!isCustom && <span className={`badge ${problem.difficulty.toLowerCase()}`}>{problem.difficulty}</span>}
          {!isCustom && <span className="muted small">~{problem.estimated_minutes} min</span>}
          <span className="timer" title="Active solving time">Time {clock(finished ? finished.seconds : seconds)}</span>
        </div>
        <p className="statement">{problem.statement}</p>
        <MathText latex={problem.latex} block />
      </section>

      {example && (
        <details className="card example">
          <summary>Study a worked example</summary>
          <p className="muted small">A similar problem, solved step by step: <MathText latex={example.problem_latex} /></p>
          <ol className="example-steps">
            {example.trace.map((t, i) => (
              <li key={i}><MathText latex={t.latex} block /><p className="muted small">{t.note}</p></li>
            ))}
          </ol>
        </details>
      )}

      <section className="card">
        <h2>Your steps</h2>
        {resumeNote && !finished && <p className="notice">{resumeNote}</p>}
        {steps.length === 0 && (
          <p className="muted">
            Write one step at a time. For example, start with d/dx(3x^4) - d/dx(2x) + d/dx(7), or go straight to the derivative.
          </p>
        )}
        <ol className="steps">
          {steps.map((s, i) => <StepItem key={i} number={i + 1} step={s} />)}
        </ol>

        {!finished && (
          <form className="step-form" onSubmit={checkStep} noValidate>
            <label>Next step
              <input
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="e.g. dy/dx = 12x^3 - 2"
                autoComplete="off"
                spellCheck="false"
              />
            </label>
            <div className="preview">
              {preview?.latex && <><span className="muted small">Mathlytic reads: </span><MathText latex={preview.latex} /></>}
              {preview?.error && <span className="muted small">{preview.error}</span>}
              {!preview && <span className="muted small">A preview of your step appears here as you type.</span>}
            </div>
            {inputError && <p className="error">{inputError}</p>}
            <button type="submit" disabled={busy}>{busy ? 'Checking...' : 'Check Step'}</button>
          </form>
        )}
      </section>

      <section className="card">
        <h2>Final answer</h2>
        {finished ? (
          <div className={`result ${finished.solved ? 'solved' : 'given-up'}`}>
            <p><strong>{finished.solved ? '✓ Solved!' : 'Here is the answer.'}</strong> Active time: {clock(finished.seconds)}</p>
            <p>dy/dx = <MathText latex={finished.answerLatex} /></p>
            <div className="row-left">
              <Link className="button" to={backLink}>{isCustom ? 'Write another question' : 'Back to problems'}</Link>
              <button type="button" className="button secondary" onClick={tryAgain}>Try again</button>
            </div>
            {trace && (
              <div className="finish-block">
                <h3>How you solved it</h3>
                <SolutionPath steps={trace.steps} status={trace.status} />
              </div>
            )}
            {graph && (
              <div className="finish-block">
                <h3>Function and derivative</h3>
                <GraphChart data={graph} />
              </div>
            )}
            {attemptId && <div className="share-block"><ShareForm attemptId={attemptId} /></div>}
          </div>
        ) : (
          <form className="step-form" onSubmit={submitAnswer} noValidate>
            <label>dy/dx =
              <input
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
                placeholder="your final answer"
                autoComplete="off"
                spellCheck="false"
              />
            </label>
            {answerResult && (
              <p className={`answer-result ${answerResult.outcome}`}>
                {outcomeOf(answerResult.outcome).icon} {answerResult.message}
              </p>
            )}
            <div className="row-left">
              <button type="submit" disabled={busy}>Submit Answer</button>
              {attemptId && (
                <button type="button" className="button secondary" onClick={giveUp} disabled={busy}>Give up</button>
              )}
            </div>
          </form>
        )}
      </section>

      <details className="card help">
        <summary>How to type maths</summary>
        <table>
          <tbody>
            <tr><td>Powers</td><td><code>x^3</code>, <code>x^(-2)</code>, <code>x^(1/2)</code></td></tr>
            <tr><td>Multiply</td><td><code>3x^2</code> or <code>3*x^2</code></td></tr>
            <tr><td>Fractions</td><td><code>1/x^2</code>, <code>(2/3)x^3</code></td></tr>
            <tr><td>Square root</td><td><code>sqrt(x)</code></td></tr>
            <tr><td>Not finished yet</td><td><code>d/dx(3x^4) - d/dx(2x)</code></td></tr>
            <tr><td>Starting with dy/dx</td><td><code>dy/dx = 12x^3 - 2</code> works too</td></tr>
          </tbody>
        </table>
      </details>
    </main>
  )
}