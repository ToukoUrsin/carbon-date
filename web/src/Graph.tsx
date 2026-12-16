import { useEffect, useMemo, useRef, useState, type ReactElement } from 'react'
import { Commit, allowed, movedKind, year } from './lib'
const DAY = 86400, WEEK = 7 * DAY
function weekStart(t: number) { const d = new Date(t * 1000); const s = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) / 1000; return s - d.getUTCDay() * DAY }

/** Two rows on one time axis at the same scale: where the commits' dates put them, and where their contents allow them to be. */
export default function Graph({ commits, play = true, amber = false }: { commits: Commit[]; play?: boolean; amber?: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(900)
  const [moved, setMoved] = useState(false)
  useEffect(() => {
    const el = ref.current; if (!el) return
    const ro = new ResizeObserver(e => setW(Math.max(280, Math.floor(e[0].contentRect.width))))
    ro.observe(el); return () => ro.disconnect()
  }, [])
  useEffect(() => {
    setMoved(false)
    if (!play) { setMoved(true); return }
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const t = setTimeout(() => setMoved(true), reduce ? 0 : 1600)
    return () => clearTimeout(t)
  }, [commits, play])
  const g = useMemo(() => {
    if (!commits.length) return null
    const ts = commits.flatMap(c => [c.a, allowed(c)])
    const t0 = weekStart(Math.min(...ts)), t1 = weekStart(Math.max(...ts)) + WEEK
    let weeks = Math.round((t1 - t0) / WEEK)
    const labelW = 0
    let per = 1
    while (weeks / per * 5 > w - labelW && per < 520) per++
    const cols = Math.ceil(weeks / per)
    const cell = Math.max(5, Math.min(14, Math.floor((w - labelW) / cols)))
    const colOf = (t: number) => Math.floor((weekStart(t) - t0) / WEEK / per)
    const rowOf = (t: number) => new Date(t * 1000).getUTCDay()
    // claimed counts per cell (for the green ramp)
    const count = new Map<string, number>()
    commits.forEach(c => { const k = colOf(c.a) + ',' + rowOf(c.a); count.set(k, (count.get(k) || 0) + 1) })
    const max = Math.max(1, ...count.values())
    const years: { x: number; y: number }[] = []
    for (let y = year(t0); y <= year(t1); y++) {
      const t = Date.UTC(y, 0, 1) / 1000
      if (t >= t0 && t <= t1) years.push({ x: colOf(t) * cell, y })
    }
    if (!years.length || years[0].x > 40) years.unshift({ x: 0, y: year(t0) })
    const W0 = cols * cell
    const shown: { x: number; y: number }[] = []
    years.forEach(y => { if (y.x <= W0 - 34 && (!shown.length || y.x - shown[shown.length - 1].x >= 44)) shown.push(y) })
    const lastY = year(t1 - 86400)
    if (!shown.some(s => s.y === lastY)) { const lx = Math.max(0, W0 - 34); if (!shown.length || lx - shown[shown.length - 1].x >= 36) shown.push({ x: lx, y: lastY }); else shown[shown.length - 1] = { x: lx, y: lastY } }
    years.length = 0; years.push(...shown)
    return { cols, cell, colOf, rowOf, count, max, years, per }
  }, [commits, w])
  if (!g) return <div ref={ref} className="graph-empty">No commits to draw.</div>
  const { cols, cell, colOf, rowOf, count, max, years } = g
  const rowH = 7 * cell, gap = 40, top = 40
  const H = top + rowH + gap + rowH + 4
  const W = cols * cell
  const shade = (k: string) => { const v = (count.get(k) || 0) / max; return v > 0.66 ? '#216E39' : v > 0.33 ? '#30A14E' : v > 0 ? '#40C463' : '' }
  const seen = new Set<string>()
  const claimed: ReactElement[] = []
  commits.forEach(c => { const k = colOf(c.a) + ',' + rowOf(c.a); if (seen.has(k)) return; seen.add(k)
    claimed.push(<rect key={'c' + k} x={colOf(c.a) * cell + 1} y={top + rowOf(c.a) * cell + 1} width={cell - 2} height={cell - 2} fill={shade(k)} />) })
  const lower: ReactElement[] = []
  const seen2 = new Set<string>()
  commits.forEach((c, i) => {
    const mk = movedKind(c)
    const bad = mk === 'red' || (amber && mk === 'late')
    const from = { x: colOf(c.a), y: rowOf(c.a) }, to = { x: colOf(allowed(c)), y: rowOf(allowed(c)) }
    const p = moved ? to : from
    const k = (bad ? 'r' : 'o') + p.x + ',' + p.y + (bad ? ',' + i : '')
    if (!bad && seen2.has(k)) return
    seen2.add(k)
    const dx = p.x * cell + 1, dy = top + rowH + gap + p.y * cell + 1
    lower.push(<rect key={bad ? 'm' + i : k} className={mk === 'red' ? 'cell-bad' : bad ? 'cell-late' : 'cell-ok'} width={cell - 2} height={cell - 2}
      style={{ transform: `translate(${dx}px, ${dy}px)`, transitionDelay: bad ? (Math.min(i, 60) * 12) + 'ms' : '0ms' }} />)
  })
  const land = new Map<string, number>()
  commits.forEach(c => { const mk = movedKind(c); if (mk === 'red' || (amber && mk === 'late')) { const k = colOf(allowed(c)) + ',' + rowOf(allowed(c)); land.set(k, (land.get(k) || 0) + 1) } })
  const callouts = [...land.entries()].sort((a, b) => b[1] - a[1]).slice(0, 1).map(([k, cnt]) => { const [x, y] = k.split(',').map(Number); return { x: x * cell + cell / 2, y: top + rowH + gap + y * cell + cell / 2, cnt } })
  const arcs: { d: string; kind: string }[] = []
  commits.forEach(c => { const mk = movedKind(c); if (!(mk === 'red' || (amber && mk === 'late'))) return; if (arcs.length > 80) return
    const x1 = colOf(c.a) * cell + cell / 2, y1 = top + rowOf(c.a) * cell + cell / 2, x2 = colOf(allowed(c)) * cell + cell / 2, y2 = top + rowH + gap + rowOf(allowed(c)) * cell + cell / 2
    arcs.push({ d: `M${x1},${y1} C${x1},${y1 + gap * 1.4} ${x2},${y2 - gap * 1.6} ${x2},${y2}`, kind: mk === 'red' ? 'arc-red' : 'arc-amber' }) })
  return (
    <div ref={ref} className="graph">
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Commits by the date they show, and by the earliest date their contents allow">
        <g className="grid-lines">
          {Array.from({ length: cols + 1 }, (_, i) => <line key={'a' + i} x1={i * cell} x2={i * cell} y1={top} y2={top + rowH} />)}
          {Array.from({ length: 8 }, (_, i) => <line key={'b' + i} y1={top + i * cell} y2={top + i * cell} x1={0} x2={W} />)}
          {Array.from({ length: cols + 1 }, (_, i) => <line key={'c' + i} x1={i * cell} x2={i * cell} y1={top + rowH + gap} y2={top + rowH + gap + rowH} />)}
          {Array.from({ length: 8 }, (_, i) => <line key={'d' + i} y1={top + rowH + gap + i * cell} y2={top + rowH + gap + i * cell} x1={0} x2={W} />)}
        </g>
        {years.map(y => <g key={y.y}><line className="year-tick" x1={y.x} x2={y.x} y1={4} y2={H} /><text className="year-label" x={y.x + 4} y={13}>{y.y}</text></g>)}
        <text className="row-label" x={0} y={top - 8}>WHAT THE DATES SAY</text>
        <text className="row-label" x={0} y={top + rowH + gap - 8}>WHAT THE CLOCKS SAY</text>
        {claimed}
        {lower}
        {moved && arcs.map((a, i) => <path key={'arc' + i} className={'arc ' + a.kind} d={a.d} />)}
        {moved && callouts.map((c, i) => <g key={i} className={'callout' + (amber && !commits.some(x => x.k === 'impossible') ? ' amber' : '')}><circle cx={c.x} cy={c.y} r={cell * 1.6} />
          <line x1={c.x} y1={c.y - cell * 1.6} x2={c.x} y2={top + rowH + gap - 20} />
          <text x={Math.max(80, Math.min(c.x, W - 4))} y={top + rowH + gap - 24} textAnchor="end">{c.cnt} {c.cnt === 1 ? 'commit lands' : 'commits land'} here</text></g>)}
      </svg>
    </div>
  )
}
