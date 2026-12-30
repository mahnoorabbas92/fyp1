export const OUTCOME = {
  correct: { label: 'Correct', icon: '✓' },
  incorrect: { label: 'Incorrect', icon: '✗' },
  incomplete: { label: 'Incomplete', icon: '…' },
  uncertain: { label: 'Uncertain – needs clarification', short: 'Uncertain', icon: '?' },
}

export const STATUS = { solved: 'Solved', not_solved: 'Gave up', in_progress: 'Unfinished' }

export function continueLink(attempt) {
  if (attempt.problem_id < 0) {
    return `/solve/custom?q=${encodeURIComponent(attempt.question_text || '')}&attempt=${attempt.id}`
  }
  return `/solve/${attempt.problem_id}?attempt=${attempt.id}`
}

export function retryLink(attempt) {
  return continueLink(attempt).replace(/[?&]attempt=\d+$/, '')
}

export function outcomeOf(name) {
  return OUTCOME[name] || OUTCOME.uncertain
}

export function clock(seconds) {
  const s = Math.max(0, Math.round(seconds || 0))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export function minutes(seconds) {
  const m = Math.floor((seconds || 0) / 60)
  if (m < 60) return `${m} min`
  return `${Math.floor(m / 60)}h ${m % 60}m`
}

const FUNCS = 'arcsin|arccos|arctan|sin|cos|tan|sec|csc|cot|ln|log|exp'
const group = (t) => (/^[\w.^]+$|^\([^()]*\)$/.test(t.trim()) ? t.trim() : `(${t.trim()})`)

function frac(a, b) {
  if (/^\d+$/.test(a.trim()) && /^\d+$/.test(b.trim())) return `(${a.trim()}/${b.trim()})`
  return `${group(a)}/${group(b)}`
}

export function latexToText(latex = '') {
  let s = latex.replace(/\\left|\\right/g, '').replace(/\\cdot|\\times/g, '·').replace(/\\[,;:!]/g, ' ')
  s = s.replace(new RegExp(`\\\\(${FUNCS})`, 'g'), '$1').replace(/\\operatorname\{([^{}]*)\}/g, '$1')
  let previous
  do {
    previous = s
    s = s.replace(/\^\{([^{}]*)\}/g, (_, e) => `^${group(e)}`)
    s = s.replace(/\\sqrt\{([^{}]*)\}/g, '√($1)')
    s = s.replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, (_, a, b) => frac(a, b))
    s = s.replace(new RegExp(`(${FUNCS})\\{([^{}]*)\\}`, 'g'), '$1$2')
    if (s === previous) s = s.replace(/\{([^{}]*)\}/g, '$1')
  } while (s !== previous)
  return s.replace(/\\/g, '').replace(/\s+/g, ' ').replace(/\( /g, '(').replace(/ \)/g, ')')
    .replace(/(?<![\^\d./])(\d+) (?=[a-z(√])/g, '$1').trim()
}
