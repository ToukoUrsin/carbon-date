#!/usr/bin/env python3
"""Re-pack every bundle so it carries HEAD -> main (plain 'git clone X.bundle' then checks out main),
update bytes/sha256 in manifest2.json, and measure K03's real backdate against the original first-parent dates.
Run in the sandbox: python3 scripts/fix_bundles.py"""
import json, os, subprocess, hashlib, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, '..', 'bundles')
mf = os.path.join(B, 'manifest2.json'); man = json.load(open(mf))
def git(*a, cwd=None): return subprocess.run(['git'] + list(a), cwd=cwd, check=True, capture_output=True, text=True).stdout
for c in man['cases']:
    b = os.path.join(B, c['id'] + '.bundle'); t = '/tmp/fix-' + c['id']
    shutil.rmtree(t, ignore_errors=True)
    git('clone', '-q', '--bare', b, t)
    git('symbolic-ref', 'HEAD', 'refs/heads/main', cwd=t)
    head = git('rev-parse', 'main', cwd=t).strip(); assert head == c['sha'], (c['id'], head, c['sha'])
    os.remove(b); git('bundle', 'create', '-q', b, 'HEAD', 'main', cwd=t)
    c['bundle_bytes'] = os.path.getsize(b); c['bundle_sha256'] = hashlib.sha256(open(b, 'rb').read()).hexdigest()
    if c['id'] == 'K03':
        src = '/tmp/tinybench'; shutil.rmtree(src, ignore_errors=True)
        git('clone', '-q', man['sources_used']['tinybench']['url'] + '.git', src)
        git('checkout', '-q', man['sources_used']['tinybench']['sha'], cwd=src)
        o = [int(x) for x in git('log', '--first-parent', '--format=%ct', 'HEAD', cwd=src).split()]
        n = [int(x) for x in git('log', '--format=%ct', 'main', cwd=t).split()]
        assert len(o) == len(n), (len(o), len(n))
        d = [(a - b) / 86400 for a, b in zip(o, n)]
        c['shift_days'] = round(max(d), 1); c['k03_shift_stats'] = {'n_moved': sum(1 for x in d if abs(x) > 1e-9), 'max_days': round(max(d), 2), 'min_days': round(min(d), 2)}
        print('K03', c['k03_shift_stats'])
    shutil.rmtree(t)
json.dump(man, open(mf, 'w'), indent=1)
print('repacked', len(man['cases']))
