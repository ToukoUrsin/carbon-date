#!/usr/bin/env python3
"""Carbon Date web server: static app + a small JSON API. Standard library only (plus analyze.py).
POST /api/check {"repo": "owner/name" or a GitHub URL} -> {"id"} ; GET /api/check/<id> -> state, progress, report
GET /api/report/<owner>/<name> -> a stored report (seeded examples ship in reports/)"""
import json, os, re, subprocess, threading, time, uuid, queue, shutil, http.server, socketserver, urllib.parse, mimetypes, gzip, io
import analyze
HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.environ.get('CARBON_WEB', os.path.join(HERE, '..', 'web', 'dist'))
SEED = os.path.join(HERE, 'reports')
CACHE = os.environ.get('CARBON_REPORTS', '/tmp/carbon-reports')
JOBDIR = os.environ.get('CARBON_JOBS', '/tmp/carbon-jobs')
REPOS = '/tmp/carbon-repos'
os.makedirs(CACHE, exist_ok=True); os.makedirs(REPOS, exist_ok=True); os.makedirs(JOBDIR, exist_ok=True)
MAX_COMMITS = int(os.environ.get('CARBON_MAX_COMMITS', '1500'))
JOBS = {}
Q = queue.Queue()
BADREPO = {}
RE_REPO = re.compile(r'^(?:(?:https?|git|ssh)://)?(?:git@)?(?:www\.)?(?:github\.com[/:])?([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9._-]{1,100}?)(?:\.git)?(?:/.*)?/?(?:[#?].*)?$', re.I)

def norm(s):
    s = (s or '').strip().strip('<>"\'')
    low = s.lower()
    if 'gist.github.com' in low: return 'gist'
    if re.search(r'(gitlab\.com|bitbucket\.org|codeberg\.org)', low): return 'otherhost'
    if re.match(r'^(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9-]+/?(?:[#?].*)?$', s, re.I): return 'profile'
    if re.match(r'^(?:https?://)?(?:www\.)?github\.com/', s, re.I) or s.lower().startswith('git@github.com:') or re.match(r'^[A-Za-z0-9-]+/[A-Za-z0-9._-]+/?$', s):
        m = RE_REPO.match(re.sub(r'^(https?://)(www\.)?github\.com', lambda m: 'https://github.com', s, flags=re.I))
        if m and m.group(2).lower() not in ('settings', 'orgs'): return m.group(1), m.group(2)
    return None
MSG = {'gist': 'Gists cannot be checked. Paste a repository, like github.com/owner/name.',
       'otherhost': 'Only GitHub repositories can be checked for now. Paste one like github.com/owner/name.',
       'profile': 'That is a GitHub profile. Open one of their repositories and paste its address, like github.com/owner/name.'}

def key(o, n): return ('%s__%s' % (o, n)).lower()

def compact(owner, name, head, rep):
    rows = rep['rows']; s = rep['summary']
    commits = []
    for r in rows:
        k = 'impossible' if r.get('impossible') else ('own' if r.get('own_change') else ('rebased' if r.get('rebased_note') else None))
        c = {'s': r['sha'][:10], 'a': r['at'], 'c': r['ct'], 'm': r['subject'][:90]}
        if r.get('datable'):
            fl = r['floor']
            c.update(f=int(r['floor_ts']), w=fl.get('what'), kd=fl.get('kind'), src=fl.get('src'), fi=fl.get('file'), v=bool(fl.get('verified')))
        if k: c['k'] = k
        if r.get('own_floor'): c['of'] = r['own_floor']
        commits.append(c)
    return {'repo': '%s/%s' % (owner, name), 'url': 'https://github.com/%s/%s' % (owner, name), 'head': head,
            'analyzed_at': int(time.time()), 'v': analyze.VERSION, 'summary': s, 'commits': commits, 'max_commits': MAX_COMMITS}

def run(job):
    owner, name = job['owner'], job['name']
    t0 = time.time()
    def prog(m):
        job['progress'] = m
        print('job %s/%s %.1fs %s' % (owner, name, time.time() - t0, m), flush=True)
    try:
        env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
        prog('finding the repository')
        ls = subprocess.run(['git', 'ls-remote', 'https://github.com/%s/%s' % (owner, name), 'HEAD'], capture_output=True, text=True, timeout=30, env=env)
        if ls.returncode == 0 and not ls.stdout.strip():
            raise ValueError('%s/%s is empty: it has no commits to check.' % (owner, name))
        if ls.returncode != 0 or not ls.stdout.strip():
            raise ValueError('We could not find a public GitHub repository called %s/%s.' % (owner, name))
        head = ls.stdout.split()[0]
        cp = os.path.join(CACHE, key(owner, name) + '.json')
        if os.path.exists(cp) and not expired(cp) and json.load(open(cp)).get('v') == analyze.VERSION:
            old = regrade(json.load(open(cp)))
            if old.get('head') == head:
                job.update(state='done', report=old, progress='done'); return
        try:
            meta = json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/%s/%s' % (owner, name), headers={'User-Agent': 'carbon-date'}), timeout=10))
            job['repo_created'] = meta.get('created_at')
            if meta.get('size', 0) > 600 * 1024:
                raise ValueError('This repository is too large for the demo (%d MB on GitHub). Carbon Date is made for the candidate\'s own repositories; try one of those.' % (meta['size'] // 1024))
        except ValueError:
            raise
        except Exception:
            pass
        d = os.path.join(REPOS, key(owner, name))
        shutil.rmtree(d, ignore_errors=True)
        prog('copying the history (not the files)')
        cl = subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', '--single-branch', '--depth', str(MAX_COMMITS), 'https://github.com/%s/%s' % (owner, name), d],
                            capture_output=True, text=True, timeout=240, env=env)
        if cl.returncode != 0:
            raise ValueError('We could not copy this repository from GitHub. Try again in a minute.')
        n_files = 0
        p = subprocess.Popen(['git', '-C', d, 'ls-tree', '-r', '--name-only', 'HEAD'], stdout=subprocess.PIPE)
        for _ in p.stdout:
            n_files += 1
            if n_files > 60000: p.kill(); break
        p.wait()
        if n_files > 60000:
            raise ValueError('This repository is too large for the demo (over 60,000 files). Carbon Date is made for the candidate\'s own repositories; try one of those.')
        prog('dating the commits')
        rep = analyze.analyze(d, MAX_COMMITS, progress=prog, ref='HEAD', budget=int(os.environ.get('CARBON_BUDGET', '90')), max_blobs=int(os.environ.get('CARBON_MAX_BLOBS', '160')))
        if rep['summary']['commits'] >= MAX_COMMITS:
            rep['summary']['partial'] = True; rep['summary']['capped'] = MAX_COMMITS
        out = compact(owner, name, head, rep)
        out['repo_created'] = job.get('repo_created')
        json.dump(out, open(cp, 'w'))
        print('job %s/%s done %.1fs level=%s' % (owner, name, time.time() - t0, out['summary']['level']), flush=True)
        job.update(state='done', report=out, progress='done')
    except subprocess.TimeoutExpired:
        job.update(state='error', error='Copying this repository from GitHub took too long. Try again in a minute.')
    except ValueError as e:
        job.update(state='error', error=str(e))
        BADREPO[('%s/%s' % (owner, name)).lower()] = (time.time(), str(e))   # not found, empty or too large: answer at once for 10 minutes
    except Exception as e:
        job.update(state='error', error='Something went wrong while dating this repository. Try again in a minute.')
        print('job error', owner, name, repr(e), flush=True)
    finally:
        shutil.rmtree(os.path.join(REPOS, key(owner, name)), ignore_errors=True)

def save_job(job):
    try:
        tmp = os.path.join(JOBDIR, job['id'] + '.tmp')
        json.dump({k: v for k, v in job.items() if k != 'report'}, open(tmp, 'w')); os.replace(tmp, os.path.join(JOBDIR, job['id'] + '.json'))
    except Exception: pass

def load_job(jid):
    p = os.path.join(JOBDIR, jid + '.json')
    if not os.path.exists(p): return None
    j = json.load(open(p))
    if j.get('state') == 'done':
        j['report'] = stored(j['owner'], j['name'])
    return j

def worker():
    while True:
        job = Q.get()
        job['state'] = 'running'; save_job(job)
        run(job)
        save_job(job)

# jobs that were waiting or running when the machine stopped are started again
for f in sorted(os.listdir(JOBDIR)):
    if f.endswith('.json'):
        try:
            j = json.load(open(os.path.join(JOBDIR, f)))
            if j.get('state') in ('queued', 'running'):
                j['state'] = 'queued'; JOBS[j['id']] = j; Q.put(j)
            elif time.time() - j.get('t', 0) > 7 * 86400:
                os.remove(os.path.join(JOBDIR, f))
        except Exception: pass
for _ in range(int(os.environ.get('CARBON_WORKERS', '2'))):
    threading.Thread(target=worker, daemon=True).start()

KEEP_DAYS = 30  # reports of checked repositories are deleted after this; seeded examples stay

def expired(p):
    try:
        if time.time() - os.path.getmtime(p) > KEEP_DAYS * 86400:
            os.remove(p); return True
    except OSError: return True
    return False

def regrade(rep):
    """Reports stored before the three-commit rule: apply the current grading (see analyze.RED_MIN)."""
    s = rep.get('summary', {})
    if s.get('level') == 'red' and s.get('impossible', 0) < analyze.RED_MIN: s['level'] = 'amber'
    if s.get('commits', 0) >= rep.get('max_commits', 10 ** 9) and not s.get('capped'):
        s['partial'] = True; s['capped'] = rep['max_commits']
    if 'pre_1980' not in s:
        early = [c['a'] for c in rep.get('commits', []) if c.get('a') is not None and c['a'] < 315532800]
        s['pre_1980'] = {'commits': len(early), 'earliest': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(min(early)))} if early else None
        if early and s.get('level') in ('green', 'grey'): s['level'] = 'amber'
    return rep

def stored(owner, name):
    for base in (SEED, CACHE):
        p = os.path.join(base, key(owner, name) + '.json')
        if os.path.exists(p) and not (base == CACHE and expired(p)):
            r = json.load(open(p))
            if base == CACHE and r.get('v') != analyze.VERSION: return None   # made by an older analyzer: check again
            r = regrade(r)
            if base == SEED: r['seed'] = True
            else: r['expires_at'] = int(os.path.getmtime(p) + KEEP_DAYS * 86400)
            return r
    return None

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, fmt, *a): pass
    def send(self, code, body, ctype='application/json', cache='no-store'):
        if isinstance(body, (dict, list)): body = json.dumps(body).encode()
        if isinstance(body, str): body = body.encode()
        gz = 'gzip' in (self.headers.get('Accept-Encoding') or '') and len(body) > 1024 and (ctype.startswith(('application/json', 'text/', 'application/javascript', 'image/svg')))
        if gz: body = gzip.compress(body, 6)
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', cache)
        if not re.match(r'^/(method)?$|^/assets/', urllib.parse.urlparse(self.path).path): self.send_header('X-Robots-Tag', 'noindex')
        if gz: self.send_header('Content-Encoding', 'gzip')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); p = u.path
        if p == '/healthz': return self.send(200, {'ok': True})
        m = re.match(r'^/api/check/([a-f0-9]{32})$', p)
        if m:
            j = JOBS.get(m.group(1)) or load_job(m.group(1))
            if not j: return self.send(404, {'error': 'unknown job'})
            pos = None
            if j['state'] == 'queued':
                ids = [x['id'] for x in list(Q.queue)]
                pos = ids.index(j['id']) + 1 if j['id'] in ids else None
            return self.send(200, {k: j.get(k) for k in ('state', 'progress', 'error', 'report', 'repo')} | {'position': pos})
        m = re.match(r'^/api/report/([^/]+)/([^/]+)$', p)
        if m:
            r = stored(m.group(1), m.group(2))
            return self.send(200, r) if r else self.send(404, {'error': 'not checked yet'})
        if p == '/robots.txt':
            return self.send(200, 'User-agent: *\nDisallow: /r/\nDisallow: /u/\nDisallow: /api/\n', 'text/plain; charset=utf-8', 'public, max-age=3600')
        if p == '/api/examples':
            ex = json.load(open(os.path.join(SEED, 'examples.json'))) if os.path.exists(os.path.join(SEED, 'examples.json')) else []
            return self.send(200, ex, cache='public, max-age=300')
        if p.startswith('/api/'):
            return self.send(404, {'error': 'not found'})
        return self.static(p)
    def do_HEAD(self):
        self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers()
    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        if p != '/api/check': return self.send(404, {'error': 'not found'})
        n = int(self.headers.get('Content-Length') or 0)
        if n > 4096:
            self.close_connection = True   # the body is not read, so the connection cannot be reused
            return self.send(413, {'error': 'too large'})
        try: body = json.loads(self.rfile.read(n) or b'{}')
        except Exception: return self.send(400, {'error': 'Send JSON like {"repo": "owner/name"}.'})
        r = norm(body.get('repo'))
        if isinstance(r, str): return self.send(400, {'error': MSG[r]})
        if r:
            bad = BADREPO.get(('%s/%s' % r).lower())
            if bad and time.time() - bad[0] < 600: return self.send(400, {'error': bad[1]})
        if not r: return self.send(400, {'error': 'Paste a GitHub repository, like github.com/owner/name. (The web page also takes an account.)'})
        owner, name = r
        old = stored(owner, name)
        if old and not old.get('seed') and time.time() - old.get('analyzed_at', 0) >= 3600:
            try:   # older than an hour: still the same answer if the repository has not changed
                ls = subprocess.run(['git', 'ls-remote', 'https://github.com/%s/%s' % (owner, name), 'HEAD'], capture_output=True, text=True, timeout=6, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
                if ls.returncode != 0 or ls.stdout.split()[:1] != [old.get('head')]: old = None
                else: old['analyzed_at_note'] = 'unchanged since'
            except Exception: old = None
        if old and (old.get('seed') or old.get('analyzed_at_note') or time.time() - old.get('analyzed_at', 0) < 3600):
            jid = uuid.uuid4().hex   # checked within the hour: the same answer, no new run
            JOBS[jid] = {'id': jid, 'owner': owner, 'name': name, 'repo': '%s/%s' % (owner, name), 'state': 'done', 'progress': 'done', 'report': old, 't': time.time()}
            save_job(JOBS[jid]); return self.send(200, {'id': jid})
        for j in JOBS.values():
            if j['owner'].lower() == owner.lower() and j['name'].lower() == name.lower() and j['state'] in ('queued', 'running'):
                return self.send(200, {'id': j['id']})
        if Q.qsize() >= 60: return self.send(503, {'error': 'Many checks are running right now. Try again in a minute.'})
        jid = uuid.uuid4().hex
        JOBS[jid] = {'id': jid, 'owner': owner, 'name': name, 'repo': '%s/%s' % (owner, name), 'state': 'queued', 'progress': 'waiting for a free slot', 't': time.time()}
        if len(JOBS) > 500:
            for k in sorted(JOBS, key=lambda k: JOBS[k]['t'])[:100]: JOBS.pop(k, None)
        save_job(JOBS[jid]); Q.put(JOBS[jid])
        return self.send(200, {'id': jid})
    def static(self, p):
        p = urllib.parse.unquote(p)
        fp = os.path.normpath(os.path.join(WEB, p.lstrip('/')))
        code = 200
        if not fp.startswith(os.path.normpath(WEB)) or not os.path.isfile(fp):
            if not re.match(r'^/(|method/?|r/[^/]+/[^/]+/?|u/[^/]+/?|[^/]+/[^/]+/?|github\.com/.*|https?:/.*|www\.github\.com/.*)$', p): code = 404
            fp = os.path.join(WEB, 'index.html')
            if not os.path.isfile(fp): return self.send(404, 'no app build', 'text/plain')
        ct = mimetypes.guess_type(fp)[0] or 'application/octet-stream'
        if fp.endswith('.js'): ct = 'application/javascript'
        if fp.endswith('.woff2'): ct = 'font/woff2'
        cache = 'public, max-age=31536000, immutable' if '/assets/' in fp else 'no-cache'
        if ct.startswith('text/') and 'charset' not in ct: ct += '; charset=utf-8'
        return self.send(code, open(fp, 'rb').read(), ct, cache)

class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8080'))
    print('carbon-date on', port, flush=True)
    S(('0.0.0.0', port), H).serve_forever()
