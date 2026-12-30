import { outcomeOf } from '../outcomes'

export default function StepPath({ path }) {
  if (!path || path.length === 0) return <span className="muted small">No steps</span>
  let step = 0
  const parts = path.map((p) => {
    const name = p.kind === 'final_answer' ? 'Answer' : `Step ${++step}`
    return { ...p, name, text: `${name}: ${outcomeOf(p.outcome).label}` }
  })
  return (
    <span className="step-path" role="img" aria-label={parts.map((p) => p.text).join(', ')}>
      {parts.map((p, i) => (
        <span key={i} title={p.text}
          className={`path-dot ${p.outcome}${p.kind === 'final_answer' ? ' answer' : ''}`}>
          {outcomeOf(p.outcome).icon}
        </span>
      ))}
    </span>
  )
}
