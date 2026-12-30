import { useEffect, useRef, useState } from 'react'

let plotly
function loadPlotly() {
  plotly ||= import('plotly.js-basic-dist-min').then((m) => m.default || m)
  return plotly
}

export const COLORS = {
  ink: '#15203b',
  muted: '#636d86',
  grid: '#e6ebf1',
  axis: '#c3ccd9',
  blue: '#2441c4',
  blueSoft: '#c9d4f6',
  derivative: '#c2410c',
}

const FONT = { family: 'Lexend, Segoe UI, system-ui, sans-serif', size: 12, color: COLORS.muted }

export function axis(extra = {}) {
  return {
    gridcolor: COLORS.grid,
    linecolor: COLORS.axis,
    zerolinecolor: COLORS.axis,
    tickfont: { color: COLORS.muted },
    title: { font: { color: COLORS.ink, size: 12 } },
    automargin: true,
    fixedrange: true,
    ...extra,
  }
}

const BASE_LAYOUT = {
  font: FONT,
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: '#ffffff',
  margin: { t: 10, r: 12, b: 44, l: 52 },
  hoverlabel: { bgcolor: '#ffffff', bordercolor: COLORS.axis, font: { family: FONT.family, color: COLORS.ink, size: 12 } },
  legend: { orientation: 'h', x: 0, y: 1.02, yanchor: 'bottom', font: { color: COLORS.ink, size: 12 } },
}

const BASE_CONFIG = {
  responsive: true,
  displaylogo: false,
  modeBarButtonsToRemove: ['select2d', 'lasso2d', 'autoScale2d', 'toggleSpikelines'],
}

export default function Plot({ data, layout, config, label, height = 300 }) {
  const ref = useRef(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    const element = ref.current
    let alive = true
    loadPlotly()
      .then((Plotly) => {
        if (!alive || !element) return
        Plotly.react(element, data, { ...BASE_LAYOUT, height, ...layout }, { ...BASE_CONFIG, ...config })
      })
      .catch(() => alive && setFailed(true))
    return () => { alive = false }
  }, [data, layout, config, height])

  useEffect(() => {
    const element = ref.current
    return () => { loadPlotly().then((Plotly) => Plotly.purge(element)).catch(() => {}) }
  }, [])

  if (failed) return <p className="muted">The chart could not be loaded. Refresh the page to try again.</p>
  return <div ref={ref} className="plot" style={{ minHeight: height }} role="img" aria-label={label} />
}
