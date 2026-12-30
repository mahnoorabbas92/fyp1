import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import MathText from '../components/MathText'

export default function Ask() {
  const { token, clearLogin } = useAuth()
  const navigate = useNavigate()
  const [text, setText] = useState('')
  const [preview, setPreview] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const previewRequest = useRef(0)

  useEffect(() => {
    setResult(null)
    if (!text.trim()) { setPreview(null); return undefined }
    const id = setTimeout(() => {
      const request = ++previewRequest.current
      const expression = text.includes('=') ? text.split('=').slice(1).join('=') : text
      api('/math/preview', { method: 'POST', token, body: { text: expression } })
        .then((data) => request === previewRequest.current && setPreview({ latex: data.latex }))
        .catch((err) => request === previewRequest.current && setPreview({ error: err.message }))
    }, 300)
    return () => clearTimeout(id)
  }, [text, token])

  async function submit(event) {
    event.preventDefault()
    setError('')
    setResult(null)
    if (!text.trim()) { setError('Please write a question first, for example: x^2 sin(x)'); return }
    setBusy(true)
    try {
      setResult(await api('/questions/preview', { method: 'POST', token, body: { question: text.trim() } }))
    } catch (err) {
      if (err.status === 401) { clearLogin(); navigate('/login') } else setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="solve">
      <h1>Write your own question</h1>
      <p className="muted">Type any function of x. Mathlytic shows a similar worked example, then checks your steps one by one.</p>

      <form className="card step-form" onSubmit={submit} noValidate>
        <label>Find dy/dx for y =
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="e.g. x^2 sin(x)"
            autoComplete="off"
            spellCheck="false"
          />
        </label>
        <div className="preview">
          {preview?.latex && <><span className="muted small">Mathlytic reads: </span><MathText latex={preview.latex} /></>}
          {preview?.error && <span className="muted small">{preview.error}</span>}
          {!preview && <span className="muted small">A preview of your question appears here as you type.</span>}
        </div>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Reading...' : 'Show example'}</button>
      </form>

      {result && (
        <>
          <section className="card">
            <h2>Your question</h2>
            <MathText latex={result.latex} block />
            {!result.model_supported && (
              <p className="notice">
                Mathlytic will check every step with maths. Its mistake-type model is trained on basic rules only, so for this
                question it will say a step is incorrect without naming the mistake.
              </p>
            )}
          </section>

          {result.example && (
            <section className="card example">
              <h2>A relevant worked example</h2>
              <p className="muted small">
                {result.example.rules?.length ? `Rules used in this example (${result.example.rules.join(', ')}): ` : 'A similar problem: '}
                <MathText latex={result.example.problem_latex} />
              </p>
              <ol className="example-steps">
                {result.example.trace.map((t, i) => (
                  <li key={i}><MathText latex={t.latex} block /><p className="muted small">{t.note}</p></li>
                ))}
              </ol>
            </section>
          )}

          <div className="card">
            <p>Ready? Solve it step by step.</p>
            <button type="button" onClick={() => navigate(`/solve/custom?q=${encodeURIComponent(text.trim())}`)}>Start solving</button>
          </div>
        </>
      )}
    </main>
  )
}
