#!/usr/bin/env python3
"""Runs Carbon Date on the surviving public repositories of GitHub accounts that public threat reports name as
North Korean IT-worker personas (Group-IB, Nisos, TheRavenFile, Ketman; list from the persona-ring spike with sources).
Public data only. Output: personas_out.json (per repo summary). Accounts are reported by source, not promoted."""
import json, subprocess, urllib.request, urllib.parse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import analyze
H = json.load(open('handles.json'))
handles = [h['handle'] for h in H]
q = "SELECT repo_name, actor_login, countIf(event_type='PushEvent') pushes, min(created_at) first, max(created_at) last FROM github_events WHERE actor_login IN (%s) AND event_type IN ('PushEvent','CreateEvent') GROUP BY repo_name, actor_login ORDER BY pushes DESC FORMAT JSON" % ','.join("'%s'" % h.replace("'", '') for h in handles)
req = urllib.request.Request('https://play.clickhouse.com/?user=play', data=q.encode(), headers={'User-Agent': 'carbon-date'})
rows = json.load(urllib.request.urlopen(req, timeout=300))['data']
print('repos in archive', len(rows), flush=True)
json.dump(rows, open('persona_repos.json', 'w'))
out = []
os.makedirs('clones', exist_ok=True)
for r in rows[:400]:
    name = r['repo_name']
    alive = subprocess.run(['git', 'ls-remote', '--heads', 'https://github.com/%s' % name], capture_output=True, text=True, timeout=60,
                           env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}).returncode == 0
    rec = {'repo': name, 'actor': r['actor_login'], 'pushes': r['pushes'], 'alive': alive}
    if alive:
        d = 'clones/' + name.replace('/', '__')
        if not os.path.isdir(d):
            subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', 'https://github.com/%s' % name, d], timeout=300,
                           env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
        try:
            rep = analyze.analyze(d, 1500)
            rec['summary'] = rep['summary']
            rec['examples'] = [{k: x.get(k) for k in ('sha', 'author', 'committer', 'floor', 'subject')} for x in rep['rows'] if x.get('impossible')][:5]
        except Exception as e:
            rec['error'] = str(e)[:200]
    out.append(rec)
    print(json.dumps({k: rec.get(k) for k in ('repo', 'alive')} | ({'level': rec['summary']['level'], 'imp': rec['summary']['impossible'], 'commits': rec['summary']['commits'], 'datable': rec['summary']['datable']} if 'summary' in rec else {})), flush=True)
    json.dump(out, open('personas_out.json', 'w'), indent=1)
