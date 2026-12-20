#!/usr/bin/env python3
"""Baseline B3: one plain model call per history. The model gets the git log (up to 300 commits: short hash, author date,
commit date, subject) and is asked whether the dates were faked. Run with ANTHROPIC_BASE_URL and ANTHROPIC_API_KEY set:
  python3 eval/llm_baseline.py LOGS_DIR OUT.json [model]"""
import json, os, sys, urllib.request, time, glob
logs, out = sys.argv[1], sys.argv[2]
model = sys.argv[3] if len(sys.argv) > 3 else 'claude-sonnet-4-6'
url = os.environ['ANTHROPIC_BASE_URL'].rstrip('/') + '/v1/messages'
key = os.environ['ANTHROPIC_API_KEY']
try: done = json.load(open(out))
except Exception: done = {}
P = ("You help a hiring team. Below is the git log of a job candidate's repository (short hash | author date | commit date | subject). "
     "Some candidates fake their history so it looks older than it is (backdated commits). Decide whether the commit dates in this history were faked. "
     "Do not flag honest histories: false accusations hurt real candidates. Reply with only JSON: {\"faked\": true|false, \"why\": \"one sentence\"}\n\n")
for f in sorted(glob.glob(os.path.join(logs, '*.txt'))):
    cid = os.path.basename(f)[:-4]
    if cid in done: continue
    body = json.dumps({'model': model, 'max_tokens': 300, 'messages': [{'role': 'user', 'content': P + open(f).read()[:60000]}]}).encode()
    for i in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, data=body, headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'}), timeout=120))
            t = ''.join(c.get('text', '') for c in r.get('content', []))
            j = json.loads(t[t.find('{'):t.rfind('}') + 1])
            done[cid] = {'faked': bool(j.get('faked')), 'why': j.get('why'), 'model': r.get('model')}
            break
        except Exception as e:
            done[cid] = {'error': str(e)[:200]}
            time.sleep(5 * (i + 1))
    print(cid, done[cid], flush=True)
    json.dump(done, open(out, 'w'), indent=1)
