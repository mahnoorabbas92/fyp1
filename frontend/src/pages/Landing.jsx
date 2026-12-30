import { useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import Logo from '../components/Logo'
import MathText from '../components/MathText'
import { outcomeOf } from '../outcomes'

const W = 320
const H = 190
const sx = (x) => 16 + ((x + 3) / 6) * (W - 32)
const sy = (y) => H - 14 - ((y + 2.5) / 5) * (H - 28)
const f = (x) => 0.25 * x ** 3 - x
const df = (x) => 0.75 * x ** 2 - 1
const AT = 1.6

const CURVE = Array.from({ length: 61 }, (_, i) => -3 + i * 0.1)
  .map((x, i) => `${i ? 'L' : 'M'}${sx(x).toFixed(1)},${sy(f(x)).toFixed(1)}`).join(' ')
const tangentY = (x) => f(AT) + df(AT) * (x - AT)

const SAMPLE = [
  { latex: '\\frac{d}{dx}(3x^4) - \\frac{d}{dx}(2x) + \\frac{d}{dx}(7)', outcome: 'correct', note: 'Correct' },
  { latex: '12x^4 - 2', outcome: 'incorrect', note: 'Exponent not reduced' },
  { latex: '12x^3 - 2', outcome: 'correct', note: 'Correct' },
]

function TangentSketch() {
  return (
    <svg className="sketch" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label="A curve with its tangent line. The slope of the tangent is the derivative.">
      <line x1={sx(-3)} x2={sx(3)} y1={sy(0)} y2={sy(0)} className="axis" />
      <line x1={sx(0)} x2={sx(0)} y1={sy(2.5)} y2={sy(-2.5)} className="axis" />
      <path d={CURVE} className="sketch-curve" />
      <line pathLength="1" className="sketch-tangent"
        x1={sx(0.2)} y1={sy(tangentY(0.2))} x2={sx(2.9)} y2={sy(tangentY(2.9))} />
      <circle cx={sx(AT)} cy={sy(f(AT))} r="5" className="sketch-point" />
      <text x={sx(2.95)} y={sy(-2.25)} textAnchor="end" className="sketch-label">tangent slope f′(1.6) = 0.92</text>
    </svg>
  )
}

export default function Landing() {
  const { state } = useLocation()
  const { token, clearLogin } = useAuth()
  const notice = state?.notice

  useEffect(() => {
    if (state?.signedOut && token) clearLogin()
  }, [state, token])
  return (
    <div className="landing">
      <header className="landing-head">
        <Logo size={34} />
        <Link to="/login">Log in</Link>
      </header>
      {notice && <p className="notice landing-notice" role="status">{notice}</p>}

      <section className="hero">
        <div className="hero-copy">
          <h1>Differentiate one step at a time.</h1>
          <p className="lede">
            Write each line of your working. Mathlytic checks it as soon as you submit it, names the mistake
            when there is one, and graphs the function and its derivative when you finish.
          </p>
          <div className="row-left">
            <Link className="button" to="/signup">Create an account</Link>
            <Link className="button secondary" to="/login">Log in</Link>
          </div>
        </div>

        <figure className="hero-demo">
          <figcaption>
            Find <MathText latex="\frac{dy}{dx}" /> for <MathText latex="y = 3x^4 - 2x + 7" />
          </figcaption>
          <ol className="demo-steps">
            {SAMPLE.map((s, i) => (
              <li key={i} className={`demo-step ${s.outcome}`}>
                <span className="demo-n">{i + 1}</span>
                <span className="demo-math"><MathText latex={s.latex} /></span>
                <span className={`outcome ${s.outcome}`}>{outcomeOf(s.outcome).icon} {s.note}</span>
              </li>
            ))}
          </ol>
          <TangentSketch />
        </figure>
      </section>

      <p className="landing-foot">
        Covers single-variable differentiation: power, sum, product, quotient and chain rules, with
        trigonometric, exponential and logarithmic functions.
      </p>
    </div>
  )
}
