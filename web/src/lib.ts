export type Commit = { s: string; a: number; c: number; m: string; f?: number; w?: string; kd?: string; src?: string; fi?: string; v?: boolean; k?: 'impossible' | 'own' | 'rebased'; of?: any }
export type Summary = { commits: number; datable: number; impossible: number; own_change: number; rebased_notes: number; one_sitting: null | { commits: number; author_span_days: number; committed_from: string; committed_to: string; author_from: string; author_to: string }; level: 'red' | 'amber' | 'green' | 'grey'; block_shift?: null | { commits: number; days: number }; tool_signature?: null | { tool: string; commits: number }; partial?: boolean; typed_clock?: null | { time: string; commits: number; days: number }; pre_1980?: null | { commits: number; earliest: string }; capped?: number; future?: null | { commits: number; latest: string }; import_markers?: number; pins: number; pins_dated: number; toolchain_facts: number; npm_hash_verified: number; seconds: number; first_author_date: string | null; last_author_date: string | null }
export type Report = { repo: string; url: string; head: string; analyzed_at: number; summary: Summary; commits: Commit[]; max_commits: number; label?: string; note?: string; expires_at?: number; seed?: boolean }
export type Example = { repo: string; title: string; note: string; synthetic?: boolean }

const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
export function day(t: number) { const d = new Date(t * 1000); return d.getUTCDate() + ' ' + MON[d.getUTCMonth()] + ' ' + d.getUTCFullYear() }
export function year(t: number) { return new Date(t * 1000).getUTCFullYear() }
export function n(x: number) { return x.toLocaleString('en-US') }
export function plural(x: number, one: string, many = one + 's') { return n(x) + ' ' + (x === 1 ? one : many) }

export async function getJSON<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, init)
  const j = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error((j as any).error || 'Request failed (' + r.status + ')')
  return j as T
}

export function parseRepo(raw: string): { repo?: string; user?: string; error?: string } {
  const s = raw.trim().replace(/^[<"']+|[>"']+$/g, '')
  const low = s.toLowerCase()
  if (!s) return { error: 'Paste a GitHub account or a public repository, like github.com/owner/name.' }
  if (low.includes('gist.github.com')) return { error: 'Gists cannot be checked. Paste a repository, like github.com/owner/name.' }
  if (/(gitlab\.com|bitbucket\.org|codeberg\.org)/.test(low)) return { error: 'Only GitHub repositories can be checked for now. Paste one like github.com/owner/name.' }
  const pm = s.match(/^(?:https?:\/\/)?(?:www\.)?github\.com\/([A-Za-z0-9-]+)\/?(?:[#?].*)?$/i) || s.match(/^@?([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))$/)
  if (pm) return { user: pm[1] }
  const m = s.match(/^(?:(?:https?|git|ssh):\/\/)?(?:git@)?(?:www\.)?(?:github\.com[/:])?([A-Za-z0-9][A-Za-z0-9-]{0,38})\/([A-Za-z0-9._-]{1,100}?)(?:\.git)?(?:\/.*)?\/?(?:[#?].*)?$/i)
  const looks = /^(?:https?:\/\/)?(?:www\.)?github\.com\//i.test(s) || low.startsWith('git@github.com:') || /^[A-Za-z0-9-]+\/[A-Za-z0-9._-]+\/?$/.test(s)
  if (m && looks) return { repo: m[1] + '/' + m[2] }
  return { error: 'Paste a GitHub account or a public repository, like github.com/owner/name.' }
}

export function go(path: string) { history.pushState(null, '', path); window.dispatchEvent(new PopStateEvent('popstate')); window.scrollTo(0, 0) }

/** what the contents allow: an impossible commit cannot be older than its floor */
export function allowed(c: Commit) { return c.k === 'impossible' && c.f ? c.f : (c.c - c.a > 86400 ? c.c : c.a) }
export function movedKind(c: Commit): 'red' | 'late' | null { return c.k === 'impossible' ? 'red' : (c.c - c.a > 86400 ? 'late' : null) }

export function sourceName(kd?: string) {
  return kd === 'npm' ? 'npm registry' : kd === 'pypi' ? 'PyPI' : kd === 'crates' ? 'crates.io' : kd === 'go' ? 'Go module proxy' : kd === 'toolchain' ? 'release history' : kd === 'licence' ? 'the file itself' : 'source'
}
