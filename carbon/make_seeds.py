#!/usr/bin/env python3
"""Builds the seeded example reports in reports/ (run in a sandbox).
1. A synthetic portfolio: a small Express app whose 48 commits are dated March 2019 to November 2021 with both git dates set,
   the way a careful faker would, while its lock file is generated today. Labelled synthetic everywhere it appears.
2. Real public repositories with honest histories."""
import json, os, subprocess, sys, random, shutil, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze, server
os.makedirs(os.path.join(HERE, 'reports'), exist_ok=True)
W = '/tmp/seedwork'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
def sh(*a, cwd=None, env=None): return subprocess.run(a, cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout
examples = []
# --- synthetic portfolio
d = os.path.join(W, 'portfolio-api'); os.makedirs(d)
sh('git', 'init', '-q', '-b', 'main', cwd=d)
sh('npm', 'init', '-y', cwd=d)
sh('npm', 'install', '--silent', 'express@4.21.2', 'helmet@8.0.0', 'zod@3.24.1', cwd=d)
shutil.rmtree(os.path.join(d, 'node_modules'))
rnd = random.Random(42)
start = datetime.datetime(2019, 3, 4, 9, 0, tzinfo=datetime.timezone.utc)
files = ['src/server.js', 'src/routes/users.js', 'src/routes/orders.js', 'src/db.js', 'test/users.test.js', 'README.md']
msgs = ['Add user routes', 'Fix validation', 'Refactor db layer', 'Add order endpoints', 'Update README', 'Add tests', 'Handle errors', 'Pagination for orders', 'Add helmet', 'Clean up']
t = start
for i in range(48):
    t += datetime.timedelta(days=rnd.randint(5, 30), hours=rnd.randint(0, 8))
    f = files[i % len(files)]
    p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a') as fh: fh.write('// change %d\n' % i)
    sh('git', 'add', '-A', cwd=d)
    env = {**os.environ, 'GIT_AUTHOR_DATE': t.isoformat(), 'GIT_COMMITTER_DATE': t.isoformat(), 'GIT_AUTHOR_NAME': 'Example Candidate', 'GIT_AUTHOR_EMAIL': 'candidate@example.com', 'GIT_COMMITTER_NAME': 'Example Candidate', 'GIT_COMMITTER_EMAIL': 'candidate@example.com'}
    sh('git', 'commit', '-q', '-m', msgs[i % len(msgs)] if i else 'Initial commit', cwd=d, env=env)
rep = analyze.analyze(d, 1500, ref='HEAD')
head = sh('git', 'rev-parse', 'HEAD', cwd=d).strip()
out = server.compact('example', 'backdated-portfolio', head, rep)
out['url'] = 'https://github.com/ToukoUrsin/carbon-date/tree/main/carbon/make_seeds.py'
out['label'] = 'Synthetic example'
out['note'] = 'A demo repository built for this page: a small Express app whose 48 commits were given 2019-2021 dates, while its packages were installed in December 2026. No real person is involved.'
json.dump(out, open(os.path.join(HERE, 'reports', 'example__backdated-portfolio.json'), 'w'))
examples.append({'repo': 'example/backdated-portfolio', 'title': 'A backdated portfolio (synthetic)', 'note': '48 commits dated 2019 to 2021, packages installed in December 2026', 'synthetic': True})
print('synthetic', out['summary']['level'], out['summary']['impossible'], flush=True)
# --- a real public account named in a threat report
o, n = 'GithubRealFan', 'ninja-trader-8'
dd = os.path.join(W, n)
sh('git', 'clone', '-q', '--filter=blob:none', '--no-checkout', '--single-branch', 'https://github.com/%s/%s' % (o, n), dd)
rep = analyze.analyze(dd, 1500, ref='HEAD')
head = sh('git', 'rev-parse', 'HEAD', cwd=dd).strip()
out = server.compact(o, n, head, rep)
out['label'] = 'Named in a threat report'
out['note'] = 'This GitHub account is listed in The Raven File report "DPRK IT workers unveiled" (28 Aug 2025, theravenfile.com) among suspected North Korean IT-worker accounts. Carbon Date only reads its public history.'
json.dump(out, open(os.path.join(HERE, 'reports', server.key(o, n) + '.json'), 'w'))
sit = out['summary'].get('one_sitting') or {}
examples.insert(0, {'repo': o + '/' + n, 'title': 'A real account named in a threat report', 'note': '%d commits dated %s to %s, recorded in one sitting' % (sit.get('commits', 0), (sit.get('author_from') or '')[:4], (sit.get('author_to') or '')[:4])})
print('persona', out['summary']['level'], json.dumps(out['summary'].get('one_sitting')), flush=True)
# --- real honest repositories
for repo, title, note in [('typicode/json-server', 'typicode/json-server', 'A popular real project: consistent'), ('remy/nodemon', 'remy/nodemon', 'A real project with old rebased commits: consistent')]:
    o, n = repo.split('/')
    dd = os.path.join(W, n)
    sh('git', 'clone', '-q', '--filter=blob:none', '--no-checkout', '--single-branch', 'https://github.com/' + repo, dd)
    rep = analyze.analyze(dd, 1500, ref='HEAD')
    head = sh('git', 'rev-parse', 'HEAD', cwd=dd).strip()
    out = server.compact(o, n, head, rep)
    json.dump(out, open(os.path.join(HERE, 'reports', server.key(o, n) + '.json'), 'w'))
    examples.append({'repo': repo, 'title': title, 'note': note})
    print(repo, out['summary']['level'], out['summary']['impossible'], flush=True)
json.dump(examples, open(os.path.join(HERE, 'reports', 'examples.json'), 'w'), indent=1)
