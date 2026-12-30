import { useMemo } from 'react'
import { STATUS, latexToText } from '../outcomes'
import MathText from './MathText'
import Plot, { COLORS, axis } from './Plot'

const LIMIT = 20

function points(attempts) {
  const ordered = [...attempts].sort((a, b) => new Date(a.started_at) - new Date(b.started_at))
  return ordered.map((a, i) => {
    const judged = a.correct_steps + a.incorrect_steps
    return { ...a, number: i + 1, judged, pct: judged ? Math.round((100 * a.correct_steps) / judged) : null }
  }).slice(-LIMIT)
}

const HOVER = '<b>%{y}%</b> of steps correct<br>Attempt %{x}, %{customdata[1]}<br>'
  + '%{customdata[2]} of %{customdata[3]} steps<br>%{customdata[0]}<extra></extra>'

function markers(data, solved) {
  const rows = data.filter((p) => p.pct != null && (p.status === 'solved') === solved)
  return {
    x: rows.map((p) => p.number),
    y: rows.map((p) => p.pct),
    customdata: rows.map((p) => [latexToText(p.problem_latex), STATUS[p.status].toLowerCase(), p.correct_steps, p.judged]),
    type: 'scatter',
    mode: 'markers',
    name: solved ? 'Solved' : 'Not solved',
    marker: solved
      ? { color: COLORS.blue, size: 11, line: { color: '#ffffff', width: 2 } }
      : { color: COLORS.blue, size: 11, symbol: 'circle-open', line: { width: 2.25 } },
    hovertemplate: HOVER,
  }
}

export default function ProgressChart({ attempts }) {
  const data = useMemo(() => points(attempts), [attempts])
  const judged = data.filter((p) => p.pct != null)
  const last = judged[judged.length - 1]

  const traces = useMemo(() => [
    {
      x: data.map((p) => p.number), y: data.map((p) => p.pct), type: 'scatter', mode: 'lines',
      line: { color: COLORS.blue, width: 2 }, connectgaps: false, hoverinfo: 'skip', showlegend: false,
    },
    markers(data, true),
    markers(data, false),
  ], [data])

  const layout = useMemo(() => ({
    hovermode: 'closest',
    xaxis: axis({ title: { text: 'Attempt, oldest first' }, tickmode: 'linear', dtick: data.length > 12 ? 2 : 1, zeroline: false }),
    yaxis: axis({ title: { text: 'Steps correct' }, range: [-6, 110], tickvals: [0, 25, 50, 75, 100], ticktext: ['0%', '25%', '50%', '75%', '100%'], zeroline: false }),
    annotations: last ? [{
      x: last.number, y: last.pct, text: `<b>${last.pct}%</b>`, showarrow: false,
      xanchor: 'left', xshift: 10, yshift: 10, font: { color: COLORS.ink, size: 12 },
    }] : [],
  }), [last, data.length])

  const config = useMemo(() => ({ displayModeBar: false }), [])

  const summary = judged.length
    ? `Step accuracy for your last ${data.length} attempts, from ${judged[0].pct}% to ${last.pct}%.`
    : 'No steps have been checked yet.'

  return (
    <div className="chart">
      <Plot data={traces} layout={layout} config={config} height={280} label={summary} />
      {attempts.length > LIMIT && <p className="chart-caption">Showing your last {LIMIT} attempts.</p>}
      <details className="table-view">
        <summary>Show as table</summary>
        <table>
          <thead><tr><th>Attempt</th><th>Question</th><th>Steps correct</th><th>Result</th></tr></thead>
          <tbody>
            {data.map((p) => (
              <tr key={p.id}>
                <td>{p.number}</td>
                <td><MathText latex={p.problem_latex} /></td>
                <td>{p.judged ? `${p.correct_steps} of ${p.judged} (${p.pct}%)` : 'None checked'}</td>
                <td>{STATUS[p.status]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  )
}
