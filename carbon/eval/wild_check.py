#!/usr/bin/env python3
import json, sys, time, urllib.request
B = 'https://hk-hackthehalls.fly.dev'
def post(repo):
    r = urllib.request.urlopen(urllib.request.Request(B + '/api/check', data=json.dumps({'repo': 'github.com/' + repo}).encode(), headers={'content-type': 'application/json'}), timeout=30)
    return json.load(r)['id']
def get(i): return json.load(urllib.request.urlopen(B + '/api/check/' + i, timeout=30))
cands = [json.loads(l) for l in open(sys.argv[1])]
out = open(sys.argv[2], 'w')
pending = list(cands); running = {}
while pending or running:
    while pending and len(running) < 2:
        c = pending.pop(0)
        try: running[post(c['repo'])] = c
        except Exception as e: c['error'] = str(e); out.write(json.dumps(c) + '\n')
    time.sleep(8)
    for i, c in list(running.items()):
        try: j = get(i)
        except Exception: continue
        if j['state'] in ('done', 'error'):
            s = (j.get('report') or {}).get('summary') or {}
            c.update(state=j['state'], error=j.get('error'), level=s.get('level'), impossible=s.get('impossible'), datable=s.get('datable'), commits=s.get('commits'),
                     one_sitting=bool(s.get('one_sitting')), tool=(s.get('tool_signature') or {}).get('tool'), typed=bool(s.get('typed_clock')), shift=bool(s.get('block_shift')))
            out.write(json.dumps(c) + '\n'); out.flush(); del running[i]
            print(c['repo'], c.get('level'), c.get('impossible'), c.get('error') or '', flush=True)
