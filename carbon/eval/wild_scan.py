#!/usr/bin/env python3
"""Find public repositories created recently whose commits carry dates over a year older than the repository,
with both author and committer dates old (a careful backdate or an honest late upload). Output: candidates.jsonl"""
import json, subprocess, sys, time, datetime as dt, urllib.request, urllib.parse
TOK = subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True).stdout.strip()
def get(path):
    for i in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request('https://api.github.com' + path, headers={'Authorization': 'Bearer ' + TOK, 'Accept': 'application/vnd.github+json', 'User-Agent': 'carbon-date-research'}), timeout=30)
            return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429): time.sleep(30); continue
            return None
        except Exception: time.sleep(3)
    return None
qs = sys.argv[1:] or ['portfolio created:>2025-03-01 language:JavaScript', 'portfolio created:>2025-03-01 language:TypeScript',
      'created:>2025-06-01 language:JavaScript size:100..20000 stars:0..3', 'created:>2025-06-01 language:Python size:100..20000 stars:0..3',
      'created:>2025-06-01 language:TypeScript size:100..20000 stars:0..3', 'created:>2025-06-01 language:Rust size:100..20000 stars:0..3',
      'created:>2025-06-01 language:Go size:100..20000 stars:0..3', 'projects created:>2025-03-01 language:JavaScript']
seen, repos = set(), []
for q in qs:
    for page in range(1, 11):
        r = get('/search/repositories?' + urllib.parse.urlencode({'q': q + ' fork:false', 'per_page': 100, 'page': page, 'sort': 'updated'}))
        time.sleep(2.2)
        if not r or not r.get('items'): break
        for it in r['items']:
            if it['full_name'] in seen or it.get('fork'): continue
            seen.add(it['full_name']); repos.append({'repo': it['full_name'], 'created': it['created_at'], 'size': it['size']})
print(len(repos), 'repos', file=sys.stderr, flush=True)
out = open('wild-candidates.jsonl', 'w')
n = 0
for x in repos:
    c = dt.datetime.fromisoformat(x['created'].replace('Z', '+00:00'))
    lim = (c - dt.timedelta(days=365)).strftime('%Y-%m-%dT%H:%M:%SZ')
    cm = get('/repos/%s/commits?%s' % (x['repo'], urllib.parse.urlencode({'until': lim, 'per_page': 30})))
    n += 1
    if n % 200 == 0: print(n, file=sys.stderr, flush=True)
    if not cm: continue
    old = [k for k in cm if k['commit']['author']['date'] < lim and k['commit']['committer']['date'] < lim]
    if len(old) >= 3:
        x.update(old_commits=len(old), oldest=min(k['commit']['author']['date'] for k in old)); out.write(json.dumps(x) + '\n'); out.flush()
