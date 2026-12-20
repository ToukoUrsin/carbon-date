import { useEffect, useMemo, useState } from 'react'
import { Report, Commit, getJSON, day, year, n, plural, allowed, sourceName } from './lib'
import YearGlyph from './YearGlyph'
import Graph from './Graph'

type Job = { state: string; progress?: string; error?: string; report?: Report; position?: number | null }

export default function ReportPage({ owner, name, candidate }: { owner: string; name: string; candidate: boolean }) {
  const [rep, setRep] = useState<Report | null>(null)
  const [job, setJob] = useState<Job | null>(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    let stop = false
    setRep(null); setErr(''); setJob(null)
    ;(async () => {
      try { const r = await getJSON<Report>(`/api/report/${owner}/${name}`); if (!stop) setRep(r); return } catch {}
      try {
        const start = () => getJSON<{ id: string }>('/api/check', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ repo: owner + '/' + name }) })
        let { id } = await start(); let restarts = 0
        while (!stop) {
          let j: Job
          try { j = await getJSON<Job>('/api/check/' + id) }
          catch (e: any) {
            if (restarts < 2) { restarts++; setJob({ state: 'queued', progress: 'the check was interrupted, starting it again' }); ({ id } = await start()); await new Promise(r => setTimeout(r, 1500)); continue }
            throw e
          }
          if (stop) return
          setJob(j)
          if (j.state === 'done' && j.report) { setRep(j.report); return }
          if (j.state === 'error') { setErr(j.error || 'Something went wrong.'); return }
          await new Promise(r => setTimeout(r, 1200))
        }
      } catch (e: any) { if (!stop) setErr(e.message || 'Something went wrong.') }
    })()
    return () => { stop = true }
  }, [owner, name])

  if (err) return <div className="wrap page"><p className="crumb mono">{owner}/{name}</p><h1 className="verdict">We could not check this repository.</h1><p className="lede">{err}</p><p><a href="/">Check another repository</a></p></div>
  if (!rep) return <div className="wrap page"><p className="crumb mono">{owner}/{name}</p><h1 className="verdict">Dating the commits…</h1>
    <p className="lede" aria-live="polite">{job?.state === 'queued' && job.position ? `Waiting for a free slot (${job.position} ahead).` : (job?.progress ? cap(job.progress) + '.' : 'Starting.')} This usually takes one to two minutes.</p>
    <div className="building" aria-hidden="true"><YearGlyph from={new Date().getUTCFullYear()} cell={10} play={false} /></div></div>
  return <Body rep={rep} candidate={candidate} />
}
function amberLineCore(s: Report['summary']) { return !!(s.typed_clock || s.tool_signature || s.one_sitting || s.block_shift) }
function cap(s: string) { return s.charAt(0).toUpperCase() + s.slice(1) }

function Body({ rep, candidate }: { rep: Report; candidate: boolean }) {
  const s = rep.summary
  const bad = useMemo(() => rep.commits.filter(c => c.k === 'impossible').sort((a, b) => (b.f! - b.c) - (a.f! - a.c)), [rep])
  const [showAll, setShowAll] = useState(false)
  const [copied, setCopied] = useState(false)
  const late = s.level === 'amber' ? rep.commits.filter(c => c.c - c.a > 86400) : []
  const fromY = late.length && !bad.length ? year(Math.min(...late.map(c => c.a))) : bad.length ? year(Math.min(...bad.map(c => c.a))) : (rep.commits.length ? year(Math.min(...rep.commits.map(c => c.a))) : new Date().getUTCFullYear())
  const toY = bad.length ? year(Math.min(...bad.map(allowed))) : late.length ? year(Math.max(...late.map(c => c.c))) : undefined
  const amberLine = s.typed_clock && !s.one_sitting ? <>{n(s.typed_clock.commits)} commits on {n(s.typed_clock.days)} different days all show the same time to the second, {s.typed_clock.time}. A clock does not repeat like that; typed dates do.</> : s.tool_signature ? <>The commit messages match {s.tool_signature.tool}, a public tool for drawing contribution graphs.</>
    : s.one_sitting ? <>{n(s.one_sitting.commits)} commits showing dates across {n(s.one_sitting.author_span_days)} days were all recorded within one hour on {day(Date.parse(s.one_sitting.committed_from) / 1000)}.</>
    : s.block_shift ? <>{n(s.block_shift.commits)} commits were each recorded about {n(s.block_shift.days)} days after the date they show.</>
    : s.future ? <>{plural(s.future.commits, 'commit is', 'commits are')} dated as late as {day(Date.parse(s.future.latest) / 1000)}, a day no clock has reached yet. Dates like that are typed in.</>
    : s.pre_1980 ? <>{plural(s.pre_1980.commits, 'commit is', 'commits are')} dated {day(Date.parse(s.pre_1980.earliest) / 1000)}, before any version control in use today existed. Dates like that are typed in.</> : null
  const fewBad = s.level === 'amber' && s.impossible > 0
  const verdict = fewBad ? <>{plural(s.impossible, 'commit was', 'commits were')} recorded before something inside {s.impossible === 1 ? 'it' : 'them'} existed.</>
    : s.level === 'amber' ? ((s.pre_1980 || s.future) && !amberLineCore(s) ? <>This history shows dates no computer recorded.</> : <>This history was recorded in one go, long after the dates it shows.</>) : s.level === 'red'
    ? <>{plural(s.impossible, 'commit was', 'commits were')} recorded before something inside {s.impossible === 1 ? 'it' : 'them'} existed.</>
    : s.level === 'grey' ? <>Nothing in this repository can be dated.</>
    : s.partial ? <>No impossible dates in the part we checked.</> : <>Every datable commit is consistent with its contents.</>
  const sub = fewBad ? <>{s.impossible === 1 ? 'It contains' : 'They contain'} a package or tool version first published after the date {s.impossible === 1 ? 'it carries' : 'they carry'}. One or two such commits happen honestly when an owner rewrites a history later and keeps the old dates (2 of 30 real projects in our tests), so this is a question for the candidate, not proof. The record is below.</>
    : s.level === 'amber' ? <>{amberLine} That is how contribution-graph generators work. Moving or rebuilding your own repository can do it honestly too, so this is a question for the candidate, not proof.</> : s.level === 'red'
    ? <>Each one pins a package version that was published after the date the commit carries. Git cannot record that honestly unless the computer's clock was wrong. The proof for each is below.</>
    : s.level === 'grey' ? <>It has no package lock files or tool versions to check against. That is common for small projects and says nothing bad about the author.</>
    : <>{n(s.datable)} of {n(s.commits)} commits were checked against public publish dates{s.partial ? ' (a quick check: a sample of file versions and the packages reachable within a minute)' : ''}. None was recorded before its contents existed. This says the dates are possible, not that the work is the candidate's own.</>
  const link = location.origin + '/r/' + rep.repo + '?view=candidate'
  return (
    <div className="wrap page">
      {candidate && <div className="cand" role="note"><b>For the candidate.</b> This is exactly what the hiring team sees about this repository. If a finding has an honest cause (a wrong computer clock, a rebuilt history, a repository moved from another host), tell them which commits and why: the commit list below makes that easy.</div>}
      <p className="crumb"><a className="mono" href={rep.url} rel="noopener">{rep.repo}</a>{rep.label && <span className="tag">{rep.label}</span>}<span className="muted"> · checked {day(rep.analyzed_at)} at commit <span className="mono">{rep.head.slice(0, 7)}</span>{rep.expires_at ? <> · this report is deleted on {day(rep.expires_at)}</> : null}</span></p>
      {rep.note && <p className="note-line">{rep.note}</p>}
      <div className={'verdict-row lvl-' + s.level}>
        <div>
          <h1 className="verdict">{verdict}</h1>
          <p className="lede">{sub}</p>
        </div>
        {toY ? <div className="badge"><YearGlyph from={fromY} to={toY} cell={9} tone={bad.length && s.level === 'red' ? 'red' : 'amber'} label={`commits dated ${fromY}, contents from ${toY}`} /><span>{bad.length ? 'Contents from' : 'Recorded in'} {toY}</span></div> : null}
      </div>
      <section className="fig">
        <Graph commits={rep.commits} amber={s.level === 'amber'} />
        <div className="legend"><span><i className="sw g" />Where the commit dates put the work</span>{bad.length > 0 && <span><i className="sw r" />Moved to the earliest date its contents allow</span>}{s.level === 'amber' && <span><i className="sw a" />Moved to the day it was really recorded</span>}<span><i className="sw k" />Contents consistent with the date</span></div>
      </section>
      {bad.length > 0 && <section>
        <h2>The proof, commit by commit</h2>
        <div className="tbl-wrap"><table className="receipts">
          <thead><tr><th>Commit</th><th>Date it carries</th><th>It contains</th><th>First existed</th><th>Public record</th></tr></thead>
          <tbody>{(showAll ? bad : bad.slice(0, 12)).map(c => <Row key={c.s} c={c} repo={rep.repo} />)}</tbody>
        </table></div>
        {bad.length > 12 && !showAll && <button className="more" onClick={() => setShowAll(true)}>Show all {n(bad.length)}</button>}
      </section>}
      <section className="notes">
        <h2>{s.level === 'green' || s.level === 'grey' ? 'What this does and does not tell you' : 'What could explain this honestly'}</h2>
        <ul>
          {(s.level === 'red' || fewBad) && <li>Two honest causes exist: a computer with a wrong clock, or a history the owner rewrote later (squashed or reordered) while keeping the old dates. In our tests that happened to 2 of 30 real projects, with one and two such commits; every faked history had three or more. Ask which it was.</li>}
          {s.level === 'amber' && !fewBad && <li>Moving a repository from another host, squashing or rebuilding your own history, or restoring old code from a backup also records many dated commits at once. Ask which it was.</li>}
          {s.rebased_notes > 0 && <li><b>{plural(s.rebased_notes, 'commit has', 'commits have')} an old author date but a later commit date that fits the contents.</b> That is what rebasing or cherry-picking does, so {s.rebased_notes === 1 ? 'it is' : 'they are'} not counted.</li>}
          {s.import_markers ? <li><b>{n(s.import_markers)} commit messages carry Subversion or CVS import markers.</b> An import records old dates at once by design, so timing alone is not asked about here.</li> : null}
          {s.capped && <li><b>Only the newest {n(s.capped)} commits were checked.</b> Older commits in this history were not, so a finding there would not show here.</li>}
          {s.commits - s.datable > 0 && <li><b>{n(s.commits - s.datable)} of {n(s.commits)} commits contain no package lock files or tool versions</b>, so package publish dates cannot date them. That is common and says nothing bad about the author.</li>}
          {(s.level === 'green' || s.level === 'grey') && <li>Carbon Date checks whether dates are possible. It does not check whether the person in your interview wrote this code.</li>}
        </ul>
      </section>
      {!candidate && <section className="share">
        <h2>Ask the candidate</h2>
        <p>Send them the same report. They see exactly what you see and can explain any commit.</p>
        <div className="copy"><input readOnly value={link} aria-label="Link for the candidate" onFocus={e => e.currentTarget.select()} />
          <button onClick={() => { navigator.clipboard?.writeText(link).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1800) }) }}>{copied ? 'Copied' : 'Copy link'}</button></div>
      </section>}
      {s.partial && <p className="small muted">This is a quick check: to answer within a minute it looked at a sample of the config file versions and the packages it could reach in time. Skipped files can only hide findings, never create one.</p>}
      <p className="small muted">Checked {n(s.commits)} commits{s.commits >= rep.max_commits ? ` (the newest ${n(rep.max_commits)})` : ''} on the default branch in {s.seconds} s. {s.npm_hash_verified > 0 ? `${n(s.npm_hash_verified)} npm package versions matched the registry's own file hash. ` : ''}<a href="/method">How this works and its measured error rates</a>.</p>
    </div>
  )
}

function Row({ c, repo }: { c: Commit; repo: string }) {
  const gapDays = Math.round((c.f! - c.c) / 86400)
  return <tr>
    <td><a className="mono" href={`https://github.com/${repo}/commit/${c.s}`} rel="noopener">{c.s.slice(0, 7)}</a><div className="msg">{c.m}</div></td>
    <td className="mono">{day(c.c)}{c.a !== c.c && Math.abs(c.a - c.c) > 86400 ? <div className="msg">written {day(c.a)}</div> : null}</td>
    <td><span className="mono">{c.w}</span><div className="msg">in {c.fi}</div></td>
    <td className="mono red-t">{c.kd === 'licence' ? <>year {(c.w || '').match(/\d{4}/)?.[0]}</> : day(c.f!)}<div className="msg">{c.kd === 'licence' ? 'named in the licence' : gapDays + ' days later'}</div></td>
    <td><a href={c.kd === 'licence' ? `https://github.com/${repo}/blob/${c.s}/${c.fi}` : c.src} rel="noopener">{sourceName(c.kd)}</a>{c.v ? <div className="msg">file hash matches</div> : null}</td>
  </tr>
}
