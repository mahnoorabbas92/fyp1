import { useMemo } from 'react'
import MathText from './MathText'
import Plot, { COLORS, axis } from './Plot'

export default function GraphChart({ data }) {
  const drawable = !data.failed && data.f?.some((v) => v !== null)
  const traces = useMemo(() => [
    {
      x: data.x, y: data.f, type: 'scatter', mode: 'lines', name: 'f(x)', connectgaps: false,
      line: { color: COLORS.blue, width: 2.5 },
      hovertemplate: 'f(x) = %{y:.3~f}<extra></extra>',
    },
    {
      x: data.x, y: data.df, type: 'scatter', mode: 'lines', name: 'f′(x)', connectgaps: false,
      line: { color: COLORS.derivative, width: 2.5, dash: 'dash' },
      hovertemplate: 'f′(x) = %{y:.3~f}<extra></extra>',
    },
  ], [data])

  const layout = useMemo(() => ({
    hovermode: 'x unified',
    dragmode: 'zoom',
    xaxis: axis({ title: { text: 'x' }, range: [data.x_min, data.x_max], fixedrange: false, zeroline: true, hoverformat: '.2f' }),
    yaxis: axis({ title: { text: 'y' }, fixedrange: false, zeroline: true }),
  }), [data])

  const config = useMemo(() => ({
    toImageButtonOptions: { filename: 'mathlytic-graph', format: 'png', scale: 2 },
  }), [])

  if (!drawable) {
    const where = data.failed ? '' : ` for x between ${data.x_min} and ${data.x_max}`
    return <p className="muted">This function cannot be graphed{where}, so no graph is shown.</p>
  }

  return (
    <figure className="graph">
      <figcaption className="graph-formulas">
        <MathText latex={`f(x) = ${data.f_latex}`} />
        <MathText latex={`f'(x) = ${data.df_latex}`} />
      </figcaption>
      <Plot data={traces} layout={layout} config={config} height={340}
        label={`Graph of f(x) and its derivative f′(x) for x from ${data.x_min} to ${data.x_max}`} />
      <p className="chart-caption">
        Drag to zoom, use the toolbar to pan or download the graph, and double-click to reset. Click f(x) or f′(x)
        in the legend to hide or show that curve.
      </p>
    </figure>
  )
}
