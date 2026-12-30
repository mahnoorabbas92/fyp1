import { clock, outcomeOf } from '../outcomes'

function plural(n, word) {
  return `${n} ${word}${n === 1 ? '' : 's'}`
}

const COUNTED = ['first_error', 'independent_error']

function isMistake(n) {
  if (n.kind === 'final_answer') return n.outcome === 'incorrect'
  return n.role ? COUNTED.includes(n.role) : n.outcome === 'incorrect'
}

function describe(nodes, status, firstMistake, fixed) {
  const steps = nodes.filter((n) => n.kind === 'step').length
  const mistakes = nodes.filter(isMistake).length
  const carried = nodes.filter((n) => n.role === 'propagated_error').length
  const unclear = nodes.filter((n) => n.role === 'follow_on_error').length
  if (status === 'in_progress') return `Not finished yet: ${plural(steps, 'step')} so far.`
  const start = status === 'solved'
    ? `Solved in ${plural(steps, 'step')}`
    : `Gave up after ${plural(steps, 'step')}`
  if (mistakes === 0) return `${start} with no mistakes.`
  const where = `The first mistake was at ${nodes[firstMistake].name.toLowerCase()}`
  const fix = fixed >= 0 ? ` and you fixed it at ${nodes[fixed].name.toLowerCase()}.` : ', and it was not fixed.'
  const extra = [
    carried && ` ${plural(carried, 'later step')} repeated that wrong value, so ${carried === 1 ? 'it is' : 'they are'} not counted again.`,
    unclear && ` ${plural(unclear, 'later wrong step')} may come from the first mistake, so ${unclear === 1 ? 'it is' : 'they are'} not counted as new.`,
  ].filter(Boolean).join('')
  return `${start}, with ${plural(mistakes, 'mistake')}. ${where}${fix}${extra}`
}

export default function SolutionPath({ steps, status, activeSeconds }) {
  if (!steps || steps.length === 0) return <p className="muted">No steps were recorded for this attempt.</p>

  let count = 0
  const nodes = steps.map((s) => ({ ...s, name: s.kind === 'final_answer' ? 'Answer' : `Step ${++count}` }))
  const firstMistake = nodes.findIndex((n) => n.outcome === 'incorrect')
  const fixed = firstMistake < 0 ? -1 : nodes.findIndex((n, i) => i > firstMistake && n.outcome === 'correct')
  const solvedAt = status === 'solved'
    ? nodes.map((n) => n.kind === 'final_answer' && n.outcome === 'correct').lastIndexOf(true)
    : -1

  function flag(i) {
    if (i === firstMistake) return 'First mistake'
    if (i === solvedAt) return 'Solved'
    if (i === fixed) return 'Fixed'
    if (nodes[i].role === 'propagated_error') return 'Repeated'
    if (nodes[i].role === 'follow_on_error') return 'Unclear'
    if (nodes[i].role === 'independent_error') return 'New mistake'
    return ''
  }

  return (
    <div className="solution-path">
      <p className="path-summary">
        {describe(nodes, status, firstMistake, fixed)}
        {activeSeconds != null && <> Active time {clock(activeSeconds)}.</>}
      </p>
      <ol className="timeline">
        {nodes.map((n, i) => {
          const o = outcomeOf(n.outcome)
          return (
            <li key={i} className={`t-node ${n.outcome}${n.kind === 'final_answer' ? ' answer' : ''}`}>
              <span className={`t-flag${flag(i) ? ' on' : ''}`}>{flag(i)}</span>
              <span className="t-dot" aria-hidden="true">{o.icon}</span>
              <span className="t-name">{n.name}</span>
              <span className="t-outcome">{o.short || o.label}</span>
              {n.seconds_from_start != null && <span className="t-time">at {clock(n.seconds_from_start)}</span>}
            </li>
          )
        })}
      </ol>
    </div>
  )
}
