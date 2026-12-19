import { useEffect, useState } from 'react'
import { Report, getJSON, go, n } from './lib'

type Row = { repo: string; pushed: string; state: 'waiting' | 'checking' | 'done' | 'error'; report?: Report; error?: string }
const LABEL: Record<string, string> = { red: 'Recorded before its contents existed', amber: 'A question for the candidate', green: 'Consistent', grey: 'Nothing to date' }

export default function Profile({ user }: { user: string }) {
  const [rows, setRows] = useState<Row[] | null>(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    let stop = false
    setRows(null); setErr('')
    ;(async () => {
      let repos: any[]
      try {
        const r = await fetch(`https://api.github.com/users/${user}/repos?sort=pushed&per_page=100&type=owner`)
        if (r.status === 404) { setErr(`There is no GitHub account called ${user}.`); return }
        if (!r.ok) { setErr('GitHub did not answer right now (it limits how often one browser can ask). Try again in a few minutes, or paste one repository.'); return }
        repos = await r.json()
      } catch { setErr('GitHub did not answer. Try again, or paste one repository.'); return }
      const own = repos.filter(x => !x.fork && x.size > 0 && x.size < 600 * 1024).sort((a, b) => b.size - a.size).slice(0, 10)
      if (!own.length) { setErr(`${user} has no public repositories of their own to check (forks are skipped).`); return }
      const list: Row[] = own.map(x => ({ repo: x.full_name, pushed: x.pushed_at, state: 'waiting' }))
      setRows([...list])
      const upd = (i: number, p: Partial<Row>) => { list[i] = { ...list[i], ...p }; if (!stop) setRows([...list]) }
      const runOne = async (i: number) => {
        upd(i, { state: 'checking' })
        try {
          const stored = await fetch('/api/report/' + list[i].repo).then(r => r.ok ? r.json() : null).catch(() => null)
          if (stored && stored.analyzed_at * 1000 >= Date.parse(list[i].pushed)) { upd(i, { state: 'done', report: stored }); return }
          let id = ''
          for (let k = 0; k < 30 && !stop && !id; k++) {
            const r = await fetch('/api/check', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ repo: list[i].repo }) })
            if (r.status === 503) { await new Promise(res => setTimeout(res, 5000)); continue }
            const j = await r.json(); if (!r.ok) throw new Error(j.error || 'failed'); id = j.id
          }
          if (!id) throw new Error('The checker is busy. Reload this page in a minute.')
          for (let k = 0; k < 120 && !stop; k++) {
            await new Promise(r => setTimeout(r, 2000))
            const j: any = await getJSON('/api/check/' + id).catch(() => null)
            if (!j) continue
            if (j.state === 'done') { upd(i, { state: 'done', report: j.report }); return }
            if (j.state === 'error') { upd(i, { state: 'error', error: j.error }); return }
          }
        } catch (e: any) { upd(i, { state: 'error', error: e.message }) }
      }
      let next = 0
      await Promise.all([0, 1].map(async () => { while (!stop && next < list.length) { const i = next++; await runOne(i) } }))
    })()
    return () => { stop = true }
  }, [user])
  const done = rows?.filter(r => r.state === 'done') || []
  const flagged = done.filter(r => r.report && (r.report.summary.level === 'red' || r.report.summary.level === 'amber'))
  return (
    <div className="wrap page">
      <p className="crumb"><a className="mono" href={`https://github.com/${user}`} rel="noopener">github.com/{user}</a></p>
      <h1 className="verdict">{err ? 'We could not check this account.' : !rows ? 'Finding their repositories…' : rows.every(r => r.state === 'done' || r.state === 'error')
        ? (flagged.length ? `${flagged.length} of ${done.length} repositories have dates worth asking about.` : `All ${done.length} repositories have possible dates.`)
        : `Checking ${rows.length} of their own repositories…`}</h1>
      {!err && rows && rows.every(r => r.state === 'done' || r.state === 'error') && done.length > 0 && <p className="tally">{(['red', 'amber', 'green', 'grey'] as const).map(l => [l, done.filter(r => r.report?.summary.level === l).length] as const).filter(([, c]) => c > 0).map(([l, c]) => `${c} ${({ red: 'proven recorded later', amber: 'with a question', green: 'consistent', grey: 'with nothing to date' } as any)[l]}`).join(' · ')}</p>}
      {err ? <p className="lede">{err}</p> : <p className="lede">Their {rows ? rows.length : ''} largest repositories of their own (forks skipped), each checked the same way as a single repository. Open one to see its receipts.</p>}
      {rows && <div className="tbl-wrap"><table className="receipts profile">
        <thead><tr><th>Repository</th><th>Result</th><th>Commits checked</th></tr></thead>
        <tbody>{rows.map(r => <tr key={r.repo} className={r.report ? 'lvl-' + r.report.summary.level : ''}>
          <td><a className="mono" href={'/r/' + r.repo} onClick={e => { e.preventDefault(); go('/r/' + r.repo) }}>{r.repo.split('/')[1]}</a></td>
          <td>{r.state === 'done' && r.report ? <span className={'pill ' + r.report.summary.level}>{LABEL[r.report.summary.level]}{r.report.summary.level === 'green' && r.report.summary.capped ? ` (newest ${n(r.report.summary.capped)} commits)` : ''}</span> : r.state === 'error' ? <span className="msg">{r.error}</span> : <span className="msg">{r.state === 'checking' ? 'checking…' : 'waiting'}</span>}</td>
          <td className="mono">{r.report ? n(r.report.summary.commits) : ''}</td>
        </tr>)}</tbody>
      </table></div>}
    </div>
  )
}
