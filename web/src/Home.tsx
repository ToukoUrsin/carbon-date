import { useEffect, useState } from 'react'
import { Example, Report, getJSON, go, parseRepo, year, allowed, day } from './lib'
import YearGlyph from './YearGlyph'
import Graph from './Graph'

export default function Home() {
  const [v, setV] = useState('')
  const [err, setErr] = useState('')
  const [ex, setEx] = useState<Example[]>([])
  const [feat, setFeat] = useState<Report | null>(null)
  useEffect(() => {
    getJSON<Example[]>('/api/examples').then(e => {
      setEx(e)
      if (e[0]) getJSON<Report>('/api/report/' + e[0].repo).then(setFeat).catch(() => {})
    }).catch(() => {})
  }, [])
  const submit = (e: React.FormEvent) => {
    e.preventDefault()
    const r = parseRepo(v)
    if (r.user) { go('/u/' + r.user); return }
    if (!r.repo) { setErr(r.error || 'Paste a GitHub account or a public repository, like github.com/owner/name.'); return }
    go('/r/' + r.repo)
  }
  const bad = feat?.commits.filter(c => c.k === 'impossible') || []
  const amber = feat?.summary.level === 'amber'
  const late = amber ? (feat?.commits.filter(c => c.c - c.a > 86400) || []) : []
  const fromY = bad.length ? year(Math.min(...bad.map(c => c.a))) : late.length ? year(Math.min(...late.map(c => c.a))) : feat ? year(feat.commits[feat.commits.length - 1]?.a || 0) : 0
  const toY = bad.length ? year(Math.min(...bad.map(c => allowed(c)))) : late.length ? year(Math.max(...late.map(c => c.c))) : undefined
  const sit = feat?.summary.one_sitting
  return (
    <div className="wrap home">
      <section className="hero">
        <div className="hero-copy">
          <h1>Is this GitHub history as old as it looks?</h1>
          <p className="lede">Carbon Date checks each commit against dates nobody can change: the day every package it uses was first published. A commit recorded before something inside it existed shows up, with the public record that proves it.</p>
          <form className="check" onSubmit={submit} noValidate>
            <label htmlFor="repo" className="sr">GitHub account or repository</label>
            <input id="repo" value={v} onChange={e => { setV(e.target.value); setErr('') }} placeholder="github.com/candidate or a repository" autoComplete="off" spellCheck={false} inputMode="url" aria-invalid={!!err} aria-describedby={err ? 'repo-err' : undefined} />
            <button type="submit">Check dates</button>
          </form>
          {err && <p className="form-err" id="repo-err" role="alert">{err}</p>}
          <p className="hint">Tip: on any repository page, put <span className="mono">{location.host}/</span> in front of <span className="mono">github.com</span> in the address bar.</p>
          {ex.length > 0 && <div className="examples" aria-label="Examples">
            {ex.map(e => <button key={e.repo} type="button" className="ex" onClick={() => go('/r/' + e.repo)}>
              <span className="ex-title">{e.title}</span><span className="ex-note">{e.note}</span></button>)}
          </div>}
        </div>
        <figure className="hero-fig">
          {feat ? <>
            <div className="fig-head">
              <YearGlyph from={fromY} to={toY} cell={16} tone={bad.length ? 'red' : 'amber'} />
              <figcaption><span className="mono">{feat.repo}</span>{feat.label ? <span className="tag">{feat.label}</span> : null}<br />
                {bad.length ? <>Commits dated <b className="mono">{fromY}</b> contain packages first published in <b className="mono red-t">{toY}</b>.</>
                  : amber && sit ? <>{sit.commits} commits dated <b className="mono">{fromY}</b> to {year(Date.parse(sit.author_to) / 1000)} were all recorded within {Math.max(1, Math.round((Date.parse(sit.committed_to) - Date.parse(sit.committed_from)) / 60000))} minutes on <b className="mono amber-t">{day(Date.parse(sit.committed_from) / 1000)}</b>.</>
                  : <>Every datable commit is consistent.</>}</figcaption>
            </div>
            <Graph commits={feat.commits} amber={amber} />
            <div className="legend"><span><i className="sw g" />Where the commit dates put the work</span>{bad.length > 0 && <span><i className="sw r" />Moved to the earliest date its contents allow</span>}{amber && <span><i className="sw a" />Moved to the day it was really recorded</span>}</div>
          </> : <div className="fig-loading" aria-hidden="true" />}
        </figure>
      </section>
      <section className="never">
        <h2>What it will not do</h2>
        <ul>
          <li>Call anyone a fraud. It shows dates and the public records behind them; people decide.</li>
          <li>Treat a missing date as a warning. Most repositories have commits it cannot date, and that is normal.</li>
          <li>Look at faces, voices or documents. It reads public code history and public package registries only.</li>
        </ul>
      </section>
    </div>
  )
}
