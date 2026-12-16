#!/usr/bin/env python3
"""Scores Carbon Date and two cheap baselines on the independent test set (testset/cases.jsonl, written before the method ran).
Run inside a sandbox: python3 eval/run_eval.py TESTSET_DIR OUT.json
Baseline B2 (the obvious heuristic): flag a history when 10% or more of its commits have author and commit dates more than 7 days apart.
Baseline B3 (one plain model call) is run separately (eval/llm_baseline.py) from the git logs this script saves."""
import json, os, sys, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import analyze
ts_dir, out_path = sys.argv[1], sys.argv[2]
cases = [json.loads(l) for l in open(os.path.join(ts_dir, 'cases.jsonl')) if l.strip()]
if len(sys.argv) > 3:
    si, sn = map(int, sys.argv[3].split('/'))
    cases = [c for k, c in enumerate(cases) if k % sn == si]
WORK = '/tmp/carbon-eval-work'
os.makedirs(WORK, exist_ok=True); os.makedirs('eval/logs', exist_ok=True)
try: done = {r['id']: r for r in json.load(open(out_path))}
except Exception: done = {}
env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
def b2(repo, ref):
    raw = subprocess.run(['git', '-C', repo, 'log', ref or '--all', '--format=%at %ct', '-n', '4000'], capture_output=True, text=True).stdout.split('\n')
    pairs = [tuple(map(int, l.split())) for l in raw if l.strip()]
    if not pairs: return False, 0
    far = sum(1 for a, c in pairs if abs(c - a) > 7 * 86400)
    return far >= 0.1 * len(pairs), far / len(pairs)
for c in cases:
    if c['id'] in done and 'level' in done[c['id']]: continue
    rec = {'id': c['id'], 'label': c['label'], 'kind': c.get('kind')}
    t0 = time.time()
    try:
        d = os.path.join(WORK, c['id'])
        ref = None
        if c.get('bundle'):
            if not os.path.isdir(d):
                subprocess.run(['git', 'clone', '-q', '--mirror', os.path.join(ts_dir, c['bundle']), d], check=True, env=env, timeout=600)
        else:
            if not os.path.isdir(d):
                subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', c['repo_url'], d], check=True, env=env, timeout=900)
            ref = c.get('sha') or None
            if ref and subprocess.run(['git', '-C', d, 'cat-file', '-e', ref + '^{commit}'], env=env).returncode != 0:
                subprocess.run(['git', '-C', d, 'fetch', '-q', '--filter=blob:none', 'origin', ref], env=env, timeout=600)
        rep = analyze.analyze(d, 3000, ref=ref)
        s = rep['summary']
        rec.update(level=s['level'], impossible=s['impossible'], datable=s['datable'], commits=s['commits'], one_sitting=bool(s['one_sitting']),
                   examples=[{k: x.get(k) for k in ('sha', 'author', 'committer', 'floor')} for x in rep['rows'] if x.get('impossible')][:3])
        f, frac = b2(d, ref)
        rec.update(b2=f, b2_frac=round(frac, 3))
        log = subprocess.run(['git', '-C', d, 'log', ref or '--all', '--date-order', '--format=%h | author %aI | commit %cI | %s', '-n', '300'], capture_output=True, text=True).stdout
        open(os.path.join('eval/logs', c['id'] + '.txt'), 'w').write(log)
    except Exception as e:
        rec['error'] = str(e)[:300]
    rec['seconds'] = round(time.time() - t0, 1)
    done[c['id']] = rec
    print(json.dumps({k: rec.get(k) for k in ('id', 'label', 'level', 'impossible', 'b2', 'error', 'seconds')}), flush=True)
    json.dump(list(done.values()), open(out_path, 'w'), indent=1)
