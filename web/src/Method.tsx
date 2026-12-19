import { useEffect, useState } from 'react'
type Num = Record<string, any>
export default function Method() {
  const [num, setNum] = useState<Num | null>(null)
  useEffect(() => { fetch('/numbers.json').then(r => r.json()).then(setNum).catch(() => setNum({})) }, [])
  return (
    <div className="wrap page prose">
      <h1>How Carbon Date works</h1>
      <p className="lede">Git lets anyone write any date on a commit. The contribution graph on a GitHub profile trusts those dates. Carbon Date checks them against clocks the author does not control.</p>
      <h2>The clocks</h2>
      <ul>
        <li><b>Package registries.</b> A lock file pins exact package versions. npm, PyPI, crates.io and the Go module proxy record when each version was first published. For npm, the version's file hash in the lock file must match the registry's, so a private package with a public name is never used.</li>
        <li><b>Tool releases.</b> Config files name Node.js, Python, Go and Rust versions. Each version's earliest public date comes from its official release history (earliest preview, to stay on the safe side).</li>
      </ul>
      <p>A commit's <b>commit date</b> is set when the commit is recorded. If it is more than 48 hours before the first publication of something the commit contains, the commit was recorded before its contents existed. Rebases and cherry-picks keep an old <b>author date</b> but write a new commit date, so author dates alone are never treated as findings.</p>
      <h2>Measured error rates</h2>
      {!num ? <p>Loading…</p> : num.eval ? <><h3>Generated contribution graphs (real repositories, held out)</h3><Eval e={num.eval} />{num.eval4 && <><h3>Careful fakes: real portfolios re-dated years older</h3><Eval e={num.eval4} /></>}</> : <p>The evaluation runs on an independent test set written before the method was run.</p>}
      <h2>What it cannot do</h2>
      <ul>
        <li>It proves that a date is impossible; it never proves a history is honest.</li>
        <li>Repositories without lock files or tool versions cannot be dated. That is not a warning sign.</li>
        <li>Someone who knows about this check can pin old package versions on purpose.</li>
        <li>A computer with a wrong clock, or a history rewritten later with its old dates kept, produces an impossible date honestly.</li>
      </ul>
      <h2>Privacy</h2>
      <p>It reads public repositories and public registries. It stores the report (commit hashes, dates and package names) so the same link shows the same result, and nothing about the person. A report is deleted 30 days after its check (the demo examples stay). Anyone with a report's link can open it; search engines are told not to index reports. No camera, voice, ID or IP address is involved.</p>
    </div>
  )
}
function Eval({ e }: { e: Num }) {
  return <div className="tbl-wrap"><table className="receipts"><thead><tr><th>Method</th><th>Faked histories caught</th><th>Honest histories wrongly flagged</th></tr></thead>
    <tbody>{(e.rows || []).map((r: Num) => <tr key={r.name}><td>{r.name}</td><td className="mono"><span className="lbl">Caught </span>{r.caught}</td><td className="mono"><span className="lbl">Wrongly flagged </span>{r.false_flags}</td></tr>)}</tbody></table>
    {e.note && <p className="small muted">{e.note}</p>}</div>
}
