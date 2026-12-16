#!/usr/bin/env python3
"""Builds data/toolchain.json from authoritative public sources: the earliest date each toolchain version could be named.
Conservative by design: where a version had previews before its final release, the earliest public preview date is used,
so a file naming that version is only ever called impossible if it is dated before anything of that version existed."""
import json, urllib.request, datetime, re, sys, os
UA = {'User-Agent': 'carbon-date/1.0 (hackathon entry; contact via repo)'}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r: return json.load(r)
out = {"_about": "Earliest public date of each toolchain version (previews included). Built by build_toolchain.py; every group cites its source."}
# Node.js: every release ever, with date
idx = get('https://nodejs.org/dist/index.json')
node = {}
for r in idx:
    m = re.match(r'v(\d+)\.', r['version']); 
    if not m: continue
    k = m.group(1); d = r['date']
    if k not in node or d < node[k]: node[k] = d
# nightlies and release candidates of a major appear months before its first release, and dist/index.json does not list
# releases before 0.1.14, so majors below 4 are left out and every major is moved 180 days earlier
node = {k: (datetime.date.fromisoformat(v) - datetime.timedelta(days=180)).isoformat() for k, v in node.items() if int(k) >= 4}
out['node'] = {"src": "https://nodejs.org/dist/index.json (earliest release of each major, minus 180 days for nightlies and release candidates; majors below 4 not used)", "v": node}
# Python, Go: endoflife.date cycles (releaseDate = first final release); previews make the true earliest date earlier,
# so subtract the known pre-release lead (alpha 1 ~ 17 months before final for Python, rc ~ 6 weeks for Go) to stay conservative.
py = get('https://endoflife.date/api/python.json')
out['python'] = {"src": "https://endoflife.date/api/python.json releaseDate minus 540 days (alpha 1 comes about 17 months before the final release)",
  "v": {c['cycle']: (datetime.date.fromisoformat(c['releaseDate']) - datetime.timedelta(days=540)).isoformat() for c in py}}
go = get('https://endoflife.date/api/go.json')
out['go'] = {"src": "https://endoflife.date/api/go.json releaseDate minus 240 days (the Go tree names the next version when its development cycle opens, about six months before release)",
  "v": {c['cycle']: (datetime.date.fromisoformat(c['releaseDate']) - datetime.timedelta(days=240)).isoformat() for c in go}}
out['rust_edition'] = {"src": "https://doc.rust-lang.org/edition-guide/ ; conservative: well before each edition was first accepted on nightly (2018 edition stable in Rust 1.31, 2018-12-06; 2021 in 1.56, 2021-10-21; 2024 in 1.85, 2025-02-20)", "v": {"2018": "2018-03-01", "2021": "2020-10-01", "2024": "2024-03-01"}}
# GitHub Actions majors: earliest tag of each major from the releases API
acts = {}
for a in ['actions/checkout', 'actions/setup-node', 'actions/setup-python', 'actions/upload-artifact', 'actions/download-artifact', 'actions/cache', 'actions/setup-go', 'actions/setup-java']:
    try:
        rel = get(f'https://api.github.com/repos/{a}/releases?per_page=100')
    except Exception as e:
        print('skip', a, e, file=sys.stderr); continue
    v = {}
    for r in rel:
        m = re.match(r'v(\d+)', r.get('tag_name') or '')
        d = (r.get('published_at') or r.get('created_at') or '')[:10]
        if m and d:
            k = 'v' + m.group(1)
            if k not in v or d < v[k]: v[k] = d
    acts[a] = {"src": f"https://github.com/{a}/releases (earliest published release of each major; pre-releases included)", "v": v}
out['actions'] = acts
# Ubuntu runner labels: the OS release date is the earliest the label could exist (runner GA came later)
out['runner'] = {"src": "Ubuntu release dates https://wiki.ubuntu.com/Releases ; macOS/Windows GA from https://github.com/actions/runner-images (conservative: OS release date)",
  "v": {"ubuntu-20.04": "2020-04-23", "ubuntu-22.04": "2022-04-21", "ubuntu-24.04": "2024-04-25", "macos-12": "2021-10-25", "macos-13": "2022-10-24", "macos-14": "2023-09-26", "macos-15": "2024-09-16", "windows-2022": "2021-08-18", "windows-2025": "2024-11-01"}}
os.makedirs(os.path.join(os.path.dirname(__file__), 'data'), exist_ok=True)
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'data', 'toolchain.json'), 'w'), indent=1, sort_keys=True)
print(json.dumps({k: (len(v['v']) if isinstance(v, dict) and 'v' in v else (len(v) if isinstance(v, dict) else v)) for k, v in out.items()}))
