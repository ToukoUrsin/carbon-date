import { useEffect, useState } from 'react'
// 3x5 cell digits on the construction grid
const D: Record<string, string[]> = {
  '0': ['111','101','101','101','111'], '1': ['010','110','010','010','111'], '2': ['111','001','111','100','111'],
  '3': ['111','001','111','001','111'], '4': ['101','101','111','001','001'], '5': ['111','100','111','001','111'],
  '6': ['111','100','111','101','111'], '7': ['111','001','010','010','010'], '8': ['111','101','111','101','111'], '9': ['111','101','111','001','111'],
}
function cells(y: string) {
  const s = new Set<string>()
  y.split('').forEach((ch, i) => (D[ch] || D['0']).forEach((row, r) => row.split('').forEach((b, c) => { if (b === '1') s.add((i * 4 + c) + ',' + r) })))
  return s
}
/** Builds year "from" out of grid cells, then rebuilds it into year "to" (the signature move). */
export default function YearGlyph({ from, to, cell = 14, play = true, label, tone = 'red' }: { from: number; to?: number; cell?: number; play?: boolean; label?: string; tone?: 'red' | 'amber' }) {
  const [stage, setStage] = useState(0)
  useEffect(() => {
    setStage(0)
    if (!play || !to || to === from) return
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const t = setTimeout(() => setStage(1), reduce ? 0 : 1400)
    return () => clearTimeout(t)
  }, [from, to, play])
  const A = cells(String(from)), B = cells(String(to ?? from))
  const all = new Set([...A, ...B])
  const W = 15, Hh = 5, g = cell
  const moved = to && to !== from
  return (
    <svg className="glyph" viewBox={`-1 -1 ${W * g + 2} ${Hh * g + 2}`} width={W * g} height={Hh * g} role="img"
      aria-label={label || (moved ? `dated ${from}, contents from ${to}` : String(from))}>
      <g className="glyph-grid">
        {Array.from({ length: W + 1 }, (_, i) => <line key={'v' + i} x1={i * g} x2={i * g} y1={0} y2={Hh * g} />)}
        {Array.from({ length: Hh + 1 }, (_, i) => <line key={'h' + i} y1={i * g} y2={i * g} x1={0} x2={W * g} />)}
      </g>
      {[...all].map(k => {
        const [x, y] = k.split(',').map(Number)
        const inA = A.has(k), inB = B.has(k)
        const on = stage === 0 ? inA : inB
        const cls = stage === 1 && moved ? (inB ? 'gc ' + tone : 'gc') : 'gc green'
        return <rect key={k} className={cls} x={x * g + 1} y={y * g + 1} width={g - 2} height={g - 2}
          style={{ opacity: on ? 1 : 0, transitionDelay: (x * 28 + y * 18) + 'ms' }} />
      })}
    </svg>
  )
}
