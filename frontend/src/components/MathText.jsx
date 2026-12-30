import katex from 'katex'
import 'katex/dist/katex.min.css'

export default function MathText({ latex, block = false }) {
  const html = katex.renderToString(latex || '', { throwOnError: false, displayMode: block })
  return <span className={block ? 'math block' : 'math'} dangerouslySetInnerHTML={{ __html: html }} />
}