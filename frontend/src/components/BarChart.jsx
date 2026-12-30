import { useMemo } from 'react'
import Plot, { COLORS, axis } from './Plot'

function wrap(label, width = 20) {
  const lines = []
  let line = ''
  for (const word of label.split(' ')) {
    if (line && (line + ' ' + word).length > width) {
      lines.push(line)
      line = word
    } else {
      line = line ? `${line} ${word}` : word
    }
  }
  lines.push(line)
  return lines.join('<br>')
}

export default function BarChart({ rows, unit = '', ariaLabel, totalName = 'Attempted', valueName = 'Solved' }) {
  const withTotals = rows.some((r) => r.total != null)
  const labels = rows.map((r) => wrap(r.label))
  const biggest = Math.max(1, ...rows.map((r) => r.total ?? r.value))

  const traces = useMemo(() => {
    const value = {
      type: 'bar', orientation: 'h', y: labels, x: rows.map((r) => r.value), name: valueName,
      marker: { color: COLORS.blue },
      text: rows.map((r) => (withTotals ? `${r.value} of ${r.total}` : `${r.value}`)),
      textposition: 'outside', cliponaxis: false, textfont: { color: COLORS.ink },
      hovertemplate: withTotals ? `%{x} of %{customdata} ${unit}<extra></extra>` : `%{x} ${unit}<extra></extra>`,
      customdata: rows.map((r) => r.total),
      showlegend: withTotals,
    }
    if (!withTotals) return [value]
    const total = {
      type: 'bar', orientation: 'h', y: labels, x: rows.map((r) => r.total), name: totalName,
      marker: { color: COLORS.blueSoft }, hoverinfo: 'skip',
    }
    return [total, value]
  }, [rows, unit, withTotals, totalName, valueName])

  const layout = useMemo(() => ({
    barmode: 'overlay',
    bargap: 0.35,
    margin: { t: 10, r: 56, b: 30, l: 10 },
    xaxis: axis({ range: [0, biggest * 1.15], dtick: biggest <= 10 ? 1 : undefined, rangemode: 'tozero', zeroline: false }),
    yaxis: axis({ autorange: 'reversed', showgrid: false, ticks: '', tickfont: { color: COLORS.ink, size: 12 } }),
  }), [biggest])

  const config = useMemo(() => ({ displayModeBar: false }), [])

  return (
    <Plot data={traces} layout={layout} config={config} label={ariaLabel}
      height={Math.max(150, 70 + rows.length * (withTotals ? 46 : 40))} />
  )
}
