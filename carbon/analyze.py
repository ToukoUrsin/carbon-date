#!/usr/bin/env python3
"""Carbon Date analyzer.

Dates every commit of a git history against clocks its author cannot set:
  * registries: the publish time of every package version a commit pins (npm with tarball hash check, PyPI, crates.io, Go module proxy)
  * toolchains: the earliest public date of the Node/Python/Go/Rust/GitHub Actions/runner version a config file names (data/toolchain.json)
and reports, per commit, the newest such fact (its "floor": the commit cannot be older than this).

Findings (never a verdict about a person):
  impossible       the commit's COMMIT date is before its floor - SLACK. Git cannot produce this honestly except with a wrong
                   system clock: the commit was recorded before something it contains existed.
  own_change       the commit's AUTHOR date is before the floor of a fact its own change introduced (not inherited from a parent).
  rebased_note     the author date is before an inherited floor only: what rebases and cherry-picks do. Shown as a note.
  one_sitting      many commits whose author dates span months or years were all committed within one short window.
                   Honest history rewrites (filter-branch, imports) do this too, so it is context, not a finding.
Usage: analyze.py REPO_DIR [--out report.json] [--max-commits N]
"""
import subprocess, json, sys, os, re, base64, urllib.request, urllib.error, datetime, threading, time, tomllib
try:
    import orjson
    def _loads(b): return orjson.loads(b)
except Exception:
    def _loads(b): return json.loads(b)
from concurrent.futures import ThreadPoolExecutor

SLACK = 48 * 3600
RED_MIN = 3
VERSION = 10   # stored reports from another version are checked again
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_PATH = os.environ.get('CARBON_CACHE', os.path.join(HERE, 'data', 'registry_cache.json'))
UA = {'User-Agent': 'carbon-date/1.0 (+https://github.com/ToukoUrsin)'}
TOOL = json.load(open(os.path.join(HERE, 'data', 'toolchain.json')))
_lock = threading.Lock()
try:
    CACHE = json.load(open(CACHE_PATH))
except Exception:
    CACHE = {}

def ts(s):
    s = s.strip().replace('Z', '+00:00')
    if len(s) == 10:
        s += 'T00:00:00+00:00'
    d = datetime.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d.timestamp()

def iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')

def http_json(url, headers=None):
    h = dict(UA); h.update(headers or {})
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
                return _loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            time.sleep(1 + 2 * i)
        except Exception:
            time.sleep(1 + 2 * i)
    return None

def http_bytes(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): return None
            time.sleep(1 + 2 * i)
        except Exception:
            time.sleep(1 + 2 * i)
    return None

# ---------- registries: name -> {version: [publish_ts, sha512_integrity, sha1hex]} ----------
_npm_sem = threading.Semaphore(int(os.environ.get('CARBON_NPM_PARALLEL', '24')))
def npm(name, want=None):
    """version -> [publish_ts, sha512 integrity, sha1]. With want (a set of versions), only those are kept in memory."""
    k = 'npm:' + name
    if k in CACHE:
        c = CACHE[k]
        if want is None or all(v in c or ('-' + v) in c for v in want): return c
    if _dl() and time.time() > _dl(): return CACHE.get(k, {})
    with _npm_sem:
        raw = http_bytes('https://registry.npmjs.org/' + name.replace('/', '%2f'))
        d = None
        if raw is not None and len(raw) <= 2_500_000:
            try: d = _loads(raw)
            except Exception: d = None
        elif raw is not None:
            # very large package documents (typescript: 16 MB): read only the "time" map, skip the hash check
            i = raw.rfind(b'"time":{')
            j = raw.find(b'}', i) if i >= 0 else -1
            out = dict(CACHE.get(k, {}))
            if i >= 0 and j > i:
                try:
                    times = _loads(raw[i + 7:j + 1])
                    for v in (want if want is not None else times.keys()):
                        if v in times: out[v] = [ts(times[v]), None, None]
                        elif want is not None: out['-' + v] = None
                except Exception: pass
            raw = None
            with _lock: CACHE[k] = out
            return out
        raw = None
    out = dict(CACHE.get(k, {}))
    if d and 'time' in d:
        times = d['time']; vers = d.get('versions') or {}
        for v in (want if want is not None else vers.keys()):
            if v in vers and v in times:
                dist = vers[v].get('dist', {})
                out[v] = [ts(times[v]), dist.get('integrity'), dist.get('shasum')]
            elif want is not None:
                out['-' + v] = None
    d = None
    with _lock: CACHE[k] = out
    return out
DEADLINE = None
_tl = threading.local()
def _dl():
    return getattr(_tl, 'deadline', None)

def pypi_v(name, ver):
    """upload time of one version (small request; the full project JSON can be tens of MB)"""
    k = 'pypi:' + name.lower().replace('_', '-')
    c = CACHE.get(k)
    if c is not None and (ver in c or ('-' + ver) in c): return c
    if _dl() and time.time() > _dl(): return c or {}
    d = http_json('https://pypi.org/pypi/%s/%s/json' % (name, ver))
    out = dict(c or {})
    t = [ts(f['upload_time_iso_8601']) for f in ((d or {}).get('urls') or []) if f.get('upload_time_iso_8601')]
    if t: out[ver] = [min(t), None, None]
    else: out['-' + ver] = None
    with _lock: CACHE[k] = out
    return out

_full = {}
def pypi_full(name):
    k = name.lower().replace('_', '-')
    if k in _full: return _full[k]
    saved = CACHE.pop('pypi:' + k, None)
    dl = _dl(); _tl.deadline = None
    try:
        out = pypi(name)
    finally:
        _tl.deadline = dl
        CACHE.pop('pypi:' + k, None)
        if saved is not None: CACHE['pypi:' + k] = saved
    _full[k] = out
    return out

def pypi(name):
    k = 'pypi:' + name.lower().replace('_', '-')
    if k in CACHE: return CACHE[k]
    if _dl() and time.time() > _dl(): return {}
    d = http_json('https://pypi.org/pypi/%s/json' % name)
    out = {}
    if d:
        for v, files in (d.get('releases') or {}).items():
            t = [ts(f['upload_time_iso_8601']) for f in files if f.get('upload_time_iso_8601')]
            if t: out[v] = [min(t), None, None]
        # PyPI files can be deleted and uploaded again later (seen: a whole project re-uploaded in one day in 2022),
        # which moves their upload time forward. Versions that share an upload day with 2 or more other versions
        # are not used as a clock.
        days = {}
        for v, rec in out.items(): days.setdefault(int(rec[0] // 86400), []).append(v)
        for dd, vs in days.items():
            if len(vs) >= 3:
                for v in vs: out.pop(v, None)
    with _lock: CACHE[k] = out
    return out

_crates_lock = threading.Lock()
def crates(name):
    k = 'crates:' + name
    if k in CACHE: return CACHE[k]
    if _dl() and time.time() > _dl(): return {}
    with _crates_lock:   # crates.io asks for at most 1 request per second
        if _dl() and time.time() > _dl(): return {}
        time.sleep(1.0)
        d = http_json('https://crates.io/api/v1/crates/%s/versions' % name)
    out = {}
    for v in (d or {}).get('versions') or []:
        if v.get('num') and v.get('created_at'):
            out[v['num']] = [ts(v['created_at']), None, v.get('checksum')]
    with _lock: CACHE[k] = out
    return out

def gomod(mod, ver):
    k = 'go:%s@%s' % (mod, ver)
    if k in CACHE: return CACHE[k]
    if _dl() and time.time() > _dl(): return None
    esc = re.sub(r'[A-Z]', lambda m: '!' + m.group(0).lower(), mod)
    d = http_json('https://proxy.golang.org/%s/@v/%s.info' % (esc, ver))
    out = ts(d['Time']) if d and d.get('Time') else None
    with _lock: CACHE[k] = out
    return out

def save_cache():
    with _lock:
        if len(CACHE) > 40000:
            CACHE.clear()
        tmp = CACHE_PATH + '.tmp'
        json.dump(CACHE, open(tmp, 'w'))
        os.replace(tmp, CACHE_PATH)

# ---------- which files can carry a date ----------
LOCKS = ('package-lock.json', 'npm-shrinkwrap.json', 'yarn.lock', 'pnpm-lock.yaml', 'poetry.lock', 'Pipfile.lock', 'uv.lock', 'Cargo.lock', 'go.mod', 'constraints.txt')
TOOLFILES = ('package.json', '.nvmrc', '.node-version', '.python-version', 'runtime.txt', 'pyproject.toml', 'setup.py', 'setup.cfg', 'Cargo.toml', 'rust-toolchain', 'rust-toolchain.toml')
def relevant(p):
    if '/node_modules/' in '/' + p or '/vendor/' in '/' + p or '/third_party/' in '/' + p:
        return False
    b = p.rsplit('/', 1)[-1]
    if b in LOCKS or b in TOOLFILES:
        return True
    if '/' not in p and re.match(r'(LICEN[CS]E|COPYING)(\.(md|txt))?$', b, re.I):
        return True
    if re.match(r'requirements.*\.txt$', b):
        return True
    if b.startswith('Dockerfile') or b.endswith('.dockerfile'):
        return True
    if p.startswith('.github/workflows/') and b.endswith(('.yml', '.yaml')):
        return True
    return False

PUB_NPM = ('https://registry.npmjs.org/', 'https://registry.yarnpkg.com/')

def tool_fact(group, key, where):
    """earliest date of a toolchain version, conservative; returns fact or None"""
    if group == 'actions':
        # GitHub Actions major tags existed before their first listed release (measured: setup-python v2 used months
        # before its first listed v2 release), so action versions are not used as a clock.
        return None
        tbl = TOOL['actions'].get(where[0])
        if not tbl or key not in tbl['v']: return None
        return {'kind': 'toolchain', 'what': '%s@%s' % (where[0], key), 'date': ts(tbl['v'][key]), 'src': tbl['src']}
    tbl = TOOL.get(group)
    if not tbl or key not in tbl['v']: return None
    label = {'node': 'Node.js %s', 'python': 'Python %s', 'go': 'Go %s', 'rust_edition': 'Rust edition %s', 'runner': 'runner %s'}[group] % key
    return {'kind': 'toolchain', 'what': label, 'date': ts(tbl['v'][key]), 'src': tbl['src']}

def minor(v):
    m = re.match(r'(\d+)\.(\d+)', v)
    return '%s.%s' % (m.group(1), m.group(2)) if m else None

def parse(path, text):
    """-> (pins, facts). pins: (eco, name, version, integrity). facts: toolchain facts (already dated)."""
    b = path.rsplit('/', 1)[-1]
    pins, facts = [], []
    try:
        if b in ('package-lock.json', 'npm-shrinkwrap.json'):
            d = _loads(text)
            if 'packages' in d:
                for p, i in d['packages'].items():
                    if not p or 'node_modules/' not in p or i.get('link') or 'version' not in i: continue
                    r = i.get('resolved', '')
                    if r and not r.startswith(PUB_NPM): continue
                    pins.append(('npm', i.get('name') or p.split('node_modules/')[-1], i['version'], i.get('integrity')))
            else:
                def walk(deps):
                    for n, i in (deps or {}).items():
                        r = i.get('resolved', '')
                        v = i.get('version', '')
                        if v and (not r or r.startswith(PUB_NPM)) and not v.startswith(('file:', 'git', 'http', 'npm:')):
                            pins.append(('npm', n, v, i.get('integrity')))
                        walk(i.get('dependencies'))
                walk(d.get('dependencies'))
        elif b == 'yarn.lock':
            for blk in re.split(r'\n\s*\n', text):
                lines = blk.strip('\n').split('\n')
                if not lines or lines[0].startswith('#') or not lines[0].rstrip().endswith(':'): continue
                spec = lines[0].rstrip().rstrip(':').split(',')[0].strip().strip('"')
                name = spec.rsplit('@', 1)[0] if spec.rfind('@') > 0 else spec
                name = name.replace('@npm:', '@') if name.count('@') > 1 else name
                f = {}
                for l in lines[1:]:
                    m = re.match(r'\s+"?(version|resolved|integrity|checksum)"?:?\s+"?([^"\n]+)"?', l)
                    if m: f[m.group(1)] = m.group(2)
                r = f.get('resolved', '')
                if 'version' in f and (r.startswith(PUB_NPM) or '@npm:' in lines[0]) and '@workspace:' not in spec and '@patch:' not in spec and '@file:' not in spec and '@link:' not in spec:
                    integ = f.get('integrity') or ('sha1hex:' + r.split('#')[1] if '#' in r else None)
                    pins.append(('npm', name, f['version'], integ))
        elif b == 'pnpm-lock.yaml':
            for m in re.finditer(r"^\s{2}'?/?((?:@[^/@\s]+/)?[^@\s/']+)[@/](\d+\.\d+\.\d+[^:'(\s]*)", text, re.M):
                pins.append(('npm', m.group(1), m.group(2), None))
        elif re.match(r'requirements.*\.txt$', b) or b == 'constraints.txt':
            for l in text.split('\n'):
                m = re.match(r'^\s*([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*==\s*([A-Za-z0-9_.!+\-]+)', l)
                if m: pins.append(('pypi', m.group(1), m.group(3), None))
        elif b in ('poetry.lock', 'uv.lock'):
            d = tomllib.loads(text)
            for p in d.get('package', []):
                src = p.get('source') or {}
                if isinstance(src, dict) and (src.get('type') in ('git', 'directory', 'file', 'url', 'editable', 'virtual') or any(k in src for k in ('editable', 'virtual', 'directory', 'path', 'git', 'url'))): continue
                if isinstance(src, dict) and src.get('registry') and 'pypi.org' not in src.get('registry'): continue
                if p.get('name') and p.get('version'): pins.append(('pypi', p['name'], p['version'], None))
        elif b == 'Pipfile.lock':
            d = json.loads(text)
            for sec in ('default', 'develop'):
                for n, i in (d.get(sec) or {}).items():
                    v = (i.get('version') or '')
                    if v.startswith('=='): pins.append(('pypi', n, v[2:], None))
        elif b == 'Cargo.lock':
            d = tomllib.loads(text)
            for p in d.get('package', []):
                if 'registry+https://github.com/rust-lang/crates.io-index' == p.get('source'):
                    pins.append(('crates', p['name'], p['version'], p.get('checksum')))
        elif b == 'go.mod':
            m = re.search(r'^go (\d+\.\d+)', text, re.M)
            if m:
                f = tool_fact('go', m.group(1), None)
                if f: facts.append(f)
            for mm in re.finditer(r'^\s*(?:require\s+)?([\w.\-]+\.[\w.\-/~]+)\s+(v[\w.\-+]+)', text, re.M):
                mod, ver = mm.group(1), mm.group(2)
                if mod in ('go', 'toolchain') or '+incompatible' in ver and False: pass
                pins.append(('go', mod, ver, None))
        elif re.match(r'(LICEN[CS]E|COPYING)(\.(md|txt))?$', b, re.I):
            # "Copyright (c) 2019-2024 Name": a licence cannot name a year that has not started yet
            yrs = []
            for m in re.finditer(r'copyright\s*(?:\(c\)|©)?\s*((?:\d{4}\s*(?:[-–,]\s*)?)+)', text[:4000], re.I):
                yrs += [int(y) for y in re.findall(r'(\d{4})', m.group(1))]
            yrs = [y for y in yrs if 1990 <= y <= datetime.datetime.now(datetime.timezone.utc).year]
            if yrs:
                y = max(yrs)
                # 31 days of slack: some people write next year's date in December
                facts.append({'kind': 'licence', 'what': 'Copyright %d in %s' % (y, b), 'date': datetime.datetime(y, 1, 1, tzinfo=datetime.timezone.utc).timestamp() - 31 * 86400,
                              'src': 'the %s file in this commit' % b})
        elif b == 'package.json':
            d = json.loads(text)
            if isinstance(d.get('name'), str): facts.append({'kind': 'own_name', 'eco': 'npm', 'name': d['name']})
            eng = ((d.get('engines') or {}).get('node') or '')
            m = re.match(r'\s*(?:>=|\^|~)?\s*v?(\d+)', eng)
            if m and not eng.strip().startswith(('<', '*')):
                f = tool_fact('node', m.group(1), None)
                if f: facts.append(f)
        elif b in ('.nvmrc', '.node-version'):
            m = re.match(r'\s*v?(\d+)', text)
            if m:
                f = tool_fact('node', m.group(1), None)
                if f: facts.append(f)
        elif b in ('.python-version', 'runtime.txt'):
            m = re.search(r'(\d+\.\d+)', text)
            if m:
                f = tool_fact('python', m.group(1), None)
                if f: facts.append(f)
        elif b in ('pyproject.toml', 'setup.cfg', 'setup.py'):
            mn = re.search(r'^\s*name\s*=\s*["\']([A-Za-z0-9_.\-]+)["\']', text, re.M)
            if mn: facts.append({'kind': 'own_name', 'eco': 'pypi', 'name': mn.group(1)})
            m = re.search(r'(?:requires-python|python_requires)\s*[=:]\s*["\']?\s*(?:>=|~=|==)\s*(\d+\.\d+)', text)
            if m:
                f = tool_fact('python', m.group(1), None)
                if f: facts.append(f)
        elif b == 'Cargo.toml':
            mn = re.search(r'^\s*name\s*=\s*"([A-Za-z0-9_\-]+)"', text, re.M)
            if mn: facts.append({'kind': 'own_name', 'eco': 'crates', 'name': mn.group(1)})
            m = re.search(r'^\s*edition\s*=\s*"(\d{4})"', text, re.M)
            if m:
                f = tool_fact('rust_edition', m.group(1), None)
                if f: facts.append(f)
        elif b.startswith('Dockerfile') or b.endswith('.dockerfile'):
            for m in re.finditer(r'^\s*FROM\s+(?:--platform=\S+\s+)?(?:docker\.io/)?(?:library/)?(node|python|golang):v?(\d+(?:\.\d+)?)', text, re.M | re.I):
                img, v = m.group(1).lower(), m.group(2)
                if img == 'node': f = tool_fact('node', v.split('.')[0], None)
                elif img == 'python': f = tool_fact('python', minor(v) or v, None) if '.' in v else None
                else: f = tool_fact('go', minor(v) or v, None) if '.' in v else None
                if f: facts.append(f)
        elif path.startswith('.github/workflows/'):
            for m in re.finditer(r'uses:\s*["\']?(actions/[\w\-]+)@(v\d+)\b', text):
                f = tool_fact('actions', m.group(2), (m.group(1),))
                if f: facts.append(f)
            for m in re.finditer(r'runs-on:\s*["\']?([a-z]+-\d+(?:\.\d+)?)', text):
                f = tool_fact('runner', m.group(1), None)
                if f: facts.append(f)
            for m in re.finditer(r'node-version:\s*["\']?(\d+)(?:\.x)?["\']?\s*$', text, re.M):
                f = tool_fact('node', m.group(1), None)
                if f: facts.append(f)
            for m in re.finditer(r'python-version:\s*["\']?(\d+\.\d+)["\']?\s*$', text, re.M):
                f = tool_fact('python', m.group(1), None)
                if f: facts.append(f)
    except Exception:
        pass
    return pins, facts

def same_tarball(lockint, sha512, sha1hex):
    if not lockint: return None
    if lockint.startswith('sha1hex:'): return (lockint[8:] == sha1hex) if sha1hex else None
    for part in lockint.split():
        if part.startswith('sha512-') and sha512:
            return part == sha512 or part in sha512.split()
        if part.startswith('sha1-') and sha1hex:
            try: return base64.b64decode(part[5:]).hex() == sha1hex
            except Exception: return None
    return None

def git(repo, *a):
    return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, errors='replace').stdout

def pin_fact(e, n, v, integ):
    if e == 'npm':
        rec = CACHE.get('npm:' + n, {}).get(v)
        if not rec: return None, 'unknown'
        m = same_tarball(integ, rec[1], rec[2])
        if m is False: return None, 'mismatch'
        return {'kind': 'npm', 'what': '%s@%s' % (n, v), 'date': rec[0], 'verified': bool(m), 'weak': m is not True,
                'src': 'https://registry.npmjs.org/%s' % n.replace('/', '%2f')}, 'ok'
    if e == 'pypi':
        rec = CACHE.get('pypi:' + n.lower().replace('_', '-'), {}).get(v)
        if not rec: return None, 'unknown'
        return {'kind': 'pypi', 'what': '%s==%s' % (n, v), 'date': rec[0], 'src': 'https://pypi.org/project/%s/%s/' % (n, v)}, 'ok'
    if e == 'crates':
        rec = crates(n).get(v)
        if not rec: return None, 'unknown'
        if integ and rec[2] and integ != rec[2]: return None, 'mismatch'
        return {'kind': 'crates', 'what': '%s %s' % (n, v), 'date': rec[0], 'verified': bool(integ and rec[2]),
                'src': 'https://crates.io/crates/%s/%s' % (n, v)}, 'ok'
    if e == 'go':
        m = re.search(r'-(\d{14})-[0-9a-f]{12}$', v)    # pseudo-version: carries the dependency commit's own time
        t = None
        if m:
            t = datetime.datetime.strptime(m.group(1), '%Y%m%d%H%M%S').replace(tzinfo=datetime.timezone.utc).timestamp()
            t2 = gomod(n, v)
            t = t2 if t2 else t
        else:
            t = gomod(n, v)
        if not t: return None, 'unknown'
        return {'kind': 'go', 'what': '%s %s' % (n, v), 'date': t, 'src': 'https://proxy.golang.org/%s/@v/%s.info' % (n, v)}, 'ok'
    return None, 'unknown'

def prefetch(repo, oids):
    """Partial clones fetch missing blobs one at a time; ask for them in a few batched fetches instead."""
    env = {**os.environ, 'GIT_NO_LAZY_FETCH': '1'}
    missing = subprocess.run(['git', '-C', repo, 'cat-file', '--batch-check'], input=('\n'.join(oids) + '\n').encode(), capture_output=True, env=env).stdout.decode()
    need = [l.split()[0] for l in missing.split('\n') if l.endswith(' missing')]
    for i in range(0, len(need), 250):
        r = subprocess.run(['git', '-C', repo, '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '-q', '--no-tags', '--no-write-fetch-head',
                            '--filter=blob:none', 'origin', *need[i:i + 250]], capture_output=True, timeout=180)
        if r.returncode != 0:
            # one unreachable object fails the whole batch: split it
            part = need[i:i + 250]
            for j in range(0, len(part), 25):
                subprocess.run(['git', '-C', repo, '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '-q', '--no-tags', '--no-write-fetch-head',
                                '--filter=blob:none', 'origin', *part[j:j + 25]], capture_output=True, timeout=120)

def analyze(repo, max_commits=4000, progress=None, ref=None, budget=None, max_blobs=None):
    t0 = time.time()
    deadline = (t0 + budget) if budget else None
    _tl.deadline = deadline
    scope = [ref] if ref else ['--all']
    raw = git(repo, 'log', *scope, '--date-order', '--format=%H\x1f%P\x1f%at\x1f%ct\x1f%ae\x1f%s', '-n', str(max_commits))
    commits = []
    for l in raw.split('\n'):
        if not l.strip(): continue
        h, parents, at, ct, ae, subj = (l.split('\x1f') + [''] * 6)[:6]
        commits.append({'sha': h, 'parents': parents.split(), 'at': int(at), 'ct': int(ct), 'subject': subj[:120], 'ae': ae.lower()})
    paths = sorted({p for p in git(repo, 'log', *scope, '--name-only', '--format=', '-n', str(max_commits)).split('\n') if p and relevant(p)})
    trees = {}
    if paths:
        # one git call: each commit's changes to the relevant files (against its first parent), then replay oldest first
        raw = git(repo, 'log', *scope, '-m', '--full-history', '--topo-order', '--raw', '--no-abbrev', '--no-renames',
                  '--format=%x01%H %P', '-n', str(max_commits), '--', *paths)
        changes = {}
        cur = None
        for l in raw.split('\n'):
            if l.startswith('\x01'):
                parts = l[1:].split(); h = parts[0]
                cur = h if h not in changes else None   # with -m, keep only the diff against the first parent
                if cur: changes[cur] = {}
            elif l.startswith(':') and cur:
                meta, p = l.split('\t', 1)
                f = meta.split()
                if relevant(p): changes[cur][p] = None if f[4].startswith('D') else f[3]
        byh = {c['sha']: c for c in commits}
        order = git(repo, 'rev-list', '--topo-order', '--reverse', *scope, '-n', str(max_commits)).split()
        def ls(h):
            out = {}
            for l in git(repo, 'ls-tree', '-r', h, '--', *paths).split('\n'):
                if not l or '\t' not in l: continue
                meta, p = l.split('\t', 1); parts = meta.split()
                if len(parts) >= 3 and parts[1] == 'blob' and relevant(p): out[p] = parts[2]
            return out
        for h in order:
            c = byh.get(h)
            if c is None: continue
            par = c['parents'][0] if c['parents'] else None
            if par is None or par not in trees:
                trees[h] = ls(h)     # root or shallow boundary
                continue
            st = dict(trees[par])
            for p, b in changes.get(h, {}).items():
                if b is None: st.pop(p, None)
                else: st[p] = b
            trees[h] = st
    for c in commits:
        trees.setdefault(c['sha'], {})
    blobs = {}
    for fs in trees.values():
        for p, bl in fs.items(): blobs.setdefault(bl, p)
    sampled = False
    if max_blobs and len(blobs) > max_blobs:
        # keep an even spread of versions per file (dates come only from files a commit really contains, so fewer files
        # can only mean fewer findings, never a wrong one)
        by_path = {}
        for c in reversed(commits):
            for p, bl in trees[c['sha']].items():
                lst = by_path.setdefault(p, [])
                if bl not in lst: lst.append(bl)
        per = max(2, max_blobs // max(1, len(by_path)))
        keep = set()
        for p, lst in by_path.items():
            if len(lst) <= per: keep.update(lst)
            else: keep.update(lst[int(i * (len(lst) - 1) / (per - 1))] for i in range(per))
        blobs = {b: p for b, p in blobs.items() if b in keep}
        trees = {h: {p: b for p, b in fs.items() if b in keep} for h, fs in trees.items()}
        sampled = True
    if blobs:
        if progress: progress('copying %d config files' % len(blobs))
        try: prefetch(repo, list(blobs.keys()))
        except Exception: pass
    if progress: progress('reading %d config files' % len(blobs))
    parsed = {}
    if blobs:
        # stream: read one file at a time and keep only its parsed pins (a lock file can be megabytes)
        # blobs the batched prefetch missed are fetched lazily here (slower, never silently skipped)
        pr = subprocess.Popen(['git', '-C', repo, 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        def feed():
            try:
                pr.stdin.write(('\n'.join(blobs.keys()) + '\n').encode()); pr.stdin.close()
            except Exception: pass
        threading.Thread(target=feed, daemon=True).start()
        for _ in range(len(blobs)):
            hdr = pr.stdout.readline().decode(errors='replace').split()
            if not hdr: break
            if len(hdr) < 3 or hdr[1] == 'missing':
                continue
            size = int(hdr[2]); body = pr.stdout.read(size); pr.stdout.read(1)
            bl = hdr[0]
            if bl in blobs:
                pins, facts = parse(blobs[bl], body.decode(errors='replace'))
                parsed[bl] = (list({(e, sys.intern(n), sys.intern(v), i) for (e, n, v, i) in pins}), facts)
            body = None
        pr.wait()
    for bl in blobs:
        parsed.setdefault(bl, ([], []))

    names = set(); npm_want = {}
    for pins, _ in parsed.values():
        for e, n, v, i in pins:
            names.add((e, n) if e not in ('go', 'pypi') else (e, n, v))
            if e == 'npm': npm_want.setdefault(n, set()).add(v)
    if progress: progress('looking up %d packages' % len(names))
    def fetch(x):
        _tl.deadline = deadline
        if x[0] == 'npm': npm(x[1], npm_want.get(x[1]))
        elif x[0] == 'pypi': pypi_v(x[1], x[2])
        elif x[0] == 'crates': crates(x[1])
        elif x[0] == 'go': gomod(x[1], x[2])
    with ThreadPoolExecutor(24) as ex:
        list(ex.map(fetch, names))
    own_names = set()
    for pins, facts in parsed.values():
        for f in facts:
            if f.get('kind') == 'own_name': own_names.add((f['eco'], f['name'].lower().replace('_', '-')))
    stats = {'own_package_pins_skipped': 0, 'pins': 0, 'pins_dated': 0, 'unknown_version': 0, 'hash_mismatch_dropped': 0, 'npm_hash_verified': 0, 'toolchain_facts': 0}
    blobfloor = {}
    for bl, (pins, facts) in parsed.items():
        best = None
        for e, n, v, integ in pins:
            if (e, n.lower().replace('_', '-')) in own_names:
                stats['own_package_pins_skipped'] += 1; continue
            stats['pins'] += 1
            f, st = pin_fact(e, n, v, integ)
            if st == 'unknown': stats['unknown_version'] += 1
            if st == 'mismatch': stats['hash_mismatch_dropped'] += 1
            if not f: continue
            stats['pins_dated'] += 1
            if f.get('weak'):
                stats['unverified_npm_skipped'] = stats.get('unverified_npm_skipped', 0) + 1; continue
            if f.get('verified') and f['kind'] == 'npm': stats['npm_hash_verified'] += 1
            if best is None or f['date'] > best['date']: best = f
        for f in facts:
            if f.get('kind') == 'own_name': continue
            stats['toolchain_facts'] += 1
            if best is None or f['date'] > best['date']: best = f
        if best:
            best = dict(best); best['file'] = blobs[bl]
        blobfloor[bl] = best
    rows = []
    ct_of = {c['sha']: c['ct'] for c in commits}
    # newest commit date among each commit's ancestors (parents first: commits are listed newest first)
    maxanc = {}
    for c in reversed(commits):
        m = 0
        for p in c['parents']:
            m = max(m, ct_of.get(p, 0), maxanc.get(p, 0))
        maxanc[c['sha']] = m
    for c in commits:
        files = trees[c['sha']]
        parent_files = {}
        for ph in c['parents'][:1]:
            parent_files = trees.get(ph) or {}
        floor, own = None, None
        for p, bl in files.items():
            f = blobfloor.get(bl)
            if not f: continue
            if floor is None or f['date'] > floor['date']: floor = f
            if parent_files.get(p) != bl and c['parents'] or (not c['parents']):
                if own is None or f['date'] > own['date']: own = f
        r = {'sha': c['sha'], 'author': iso(c['at']), 'committer': iso(c['ct']), 'at': c['at'], 'ct': c['ct'], 'subject': c['subject'], 'datable': floor is not None}
        if floor:
            r['floor'] = {k: (iso(v) if k == 'date' else v) for k, v in floor.items()}
            r['floor_ts'] = floor['date']
            r['impossible'] = c['ct'] < floor['date'] - SLACK
            if r['impossible'] and floor.get('kind') == 'pypi':
                # check the full release list before using a PyPI date as proof (files re-uploaded later move dates)
                nm, vv = floor['what'].split('==', 1)
                full = pypi_full(nm)
                ok = vv in full and abs(full[vv][0] - floor['date']) < 86400
                if not ok:
                    r['impossible'] = False; r['unverified_note'] = True
            # a commit recorded before its own parent was rebased with its old dates kept
            # (git rebase --committer-date-is-author-date); its tree comes from the newer base, so it is not a finding
            if r['impossible'] and maxanc.get(c['sha'], 0) > c['ct'] + SLACK:
                r['impossible'] = False; r['kept_dates_note'] = True
            r['own_change'] = (not r['impossible']) and own is not None and c['at'] < own['date'] - SLACK
            if r['own_change']:
                r['own_floor'] = {k: (iso(v) if k == 'date' else v) for k, v in own.items()}
            r['rebased_note'] = (not r['impossible']) and (not r['own_change']) and c['at'] < floor['date'] - SLACK
            r['gap_days'] = round((c['ct'] - floor['date']) / 86400, 1)
        rows.append(r)
    # history clocks (context, never proof): signs that a history was recorded in one batch or shifted as a block
    sitting, shift = None, None
    n = len(commits)
    tool = None
    TOOLS = [('gitfiti', r'^gitfiti$'), ('fake-git-history', r'^fake commit$'), ('github-activity-generator', r'^Contribution: \d{4}-\d{2}-\d{2} \d{2}:\d{2}$'), ('github-activity-generator (aliifam)', r'^commit ke \d+$'), ('a contribution-graph generator', r'^contributions?( on|:| for)? \d{4}-\d{2}-\d{2}'), ('github-spray', r'^github-spray$')]
    if n >= 5:
        for tname, pat in TOOLS:
            hits = sum(1 for c in commits if re.match(pat, c['subject'].strip().strip('"\''), re.I))
            if hits >= 0.5 * n:
                tool = {'tool': tname, 'commits': hits}; break
        if not tool:
            # messages that name their own (author) date, recorded a day or more later: how graph generators write commits
            named = 0
            for c in commits:
                d = datetime.datetime.fromtimestamp(c['at'], datetime.timezone.utc).strftime('%Y-%m-%d')
                if d in c['subject'] and c['ct'] - c['at'] > 86400: named += 1
            if named >= max(5, 0.5 * n):
                tool = {'tool': 'a contribution-graph generator (messages name their own back-dated day)', 'commits': named}
    machine = None
    if n >= 30:
        # typed clocks: half the commits show the same time of day to the second on 14 or more different days.
        # A real clock never repeats like that; midnight is left out because imports of date-only histories use it.
        tod = {}
        for c in commits:
            d = datetime.datetime.fromtimestamp(c['at'], datetime.timezone.utc)
            k = d.strftime('%H:%M:%S')
            if k == '00:00:00': continue
            tod.setdefault(k, set()).add(d.date())
        if tod:
            k, days = max(tod.items(), key=lambda kv: len(kv[1]))
            same = sum(1 for c in commits if datetime.datetime.fromtimestamp(c['at'], datetime.timezone.utc).strftime('%H:%M:%S') == k)
            if same >= 0.5 * n and len(days) >= 14:
                machine = {'time': k + ' UTC', 'commits': same, 'days': len(days)}
    if n >= 5:
        # batch: many commits recorded within one hour while the dates they show are spread over two weeks or more
        cts = sorted(commits, key=lambda c: c['ct'])
        j = 0; best = None
        for i in range(n):
            while cts[i]['ct'] - cts[j]['ct'] > 3600: j += 1
            win = cts[j:i + 1]
            authors = {}
            for c in win: authors[c['ae']] = authors.get(c['ae'], 0) + 1
            one_author = max(authors.values()) >= 0.9 * len(win) if win else False
            if len(win) >= max(5, 0.5 * n) and one_author:
                span = (max(c['at'] for c in win) - min(c['at'] for c in win)) / 86400
                if span >= 14 and (best is None or len(win) > best[0]):
                    best = (len(win), span, win[0]['ct'], win[-1]['ct'], min(c['at'] for c in win), max(c['at'] for c in win))
        if best:
            sitting = {'commits': best[0], 'author_span_days': round(best[1]), 'committed_from': iso(best[2]), 'committed_to': iso(best[3]),
                       'author_from': iso(best[4]), 'author_to': iso(best[5])}
        # block shift: almost every commit recorded the same number of days after the date it shows
        offs = sorted((c['ct'] - c['at']) / 86400 for c in commits)
        med = offs[n // 2]
        if med >= 7:
            near = sum(1 for o in offs if abs(o - med) <= 1)
            au = {}
            for c in commits: au[c['ae']] = au.get(c['ae'], 0) + 1
            if n >= 20 and near >= 0.8 * n and max(au.values()) >= 0.9 * n:
                shift = {'commits': near, 'days': round(med)}
        if not shift and not sitting:
            # rewritten by hand: one author, and most commits recorded half a year or more after the date they show
            au2 = {}
            for c in commits: au2[c['ae']] = au2.get(c['ae'], 0) + 1
            late = sum(1 for o in offs if o >= 180)
            if late >= 0.8 * n and max(au2.values()) >= 0.9 * n:
                shift = {'commits': late, 'days': round(sorted(o for o in offs if o >= 180)[late // 2])}
    dat = [r for r in rows if r['datable']]
    summary = {
        'commits': len(rows), 'datable': len(dat),
        'impossible': sum(1 for r in dat if r['impossible']),
        'own_change': sum(1 for r in dat if r.get('own_change')),
        'rebased_notes': sum(1 for r in dat if r.get('rebased_note')) + sum(1 for r in dat if r.get('kept_dates_note')),
        'one_sitting': sitting, 'block_shift': shift, 'tool_signature': tool, 'typed_clock': machine,
        'first_author_date': iso(min(c['at'] for c in commits)) if commits else None,
        'last_author_date': iso(max(c['at'] for c in commits)) if commits else None,
        'seconds': round(time.time() - t0, 1), **stats,
        'partial': bool(deadline and time.time() > deadline) or sampled,
    }
    _tl.deadline = None
    # an import from Subversion or CVS records old dates at once by design; its messages say so (git-svn-id, "(SVN r123 by x)")
    imp = sum(1 for c in commits if re.search(r'git-svn-id:|\(SVN r\d+|\bsvn path=|\[svn r\d+\]|cvs2svn', c['subject'], re.I))
    svn_import = bool(commits) and imp >= 0.5 * len(commits)
    if svn_import and not tool:
        sitting = shift = None; summary['one_sitting'] = None; summary['block_shift'] = None
    summary['import_markers'] = imp if svn_import else 0
    # dates in the future: no clock has reached them yet
    fut = [c for c in commits if max(c['at'], c['ct']) > time.time() + 2 * 86400]
    summary['future'] = {'commits': len(fut), 'latest': iso(max(max(c['at'], c['ct']) for c in fut))} if fut else None
    # dates before 1980: no version control in use today existed; such dates are typed in (e.g. 1 Jan 1970)
    early = [c for c in commits if c['at'] < 315532800]
    summary['pre_1980'] = {'commits': len(early), 'earliest': iso(min(c['at'] for c in early))} if early else None
    # Red needs RED_MIN impossible commits. One or two happen honestly when an owner rewrites a history later with
    # the old dates kept (2 of 30 real projects in test set 4 had 1 and 2); every faked history in our sets had 3+.
    # Fewer than RED_MIN is a question for the candidate (amber), never proof.
    if summary['impossible'] >= RED_MIN:
        level = 'red'
    elif summary['impossible'] or sitting or shift or tool or machine or early or fut:
        level = 'amber'
    elif dat:
        level = 'green'
    else:
        level = 'grey'
    summary['level'] = level
    save_cache()
    return {'summary': summary, 'rows': rows}

if __name__ == '__main__':
    repo = sys.argv[1]
    mx = int(sys.argv[sys.argv.index('--max-commits') + 1]) if '--max-commits' in sys.argv else 4000
    rep = analyze(repo, mx, progress=lambda m: print(m, file=sys.stderr))
    if '--out' in sys.argv:
        json.dump(rep, open(sys.argv[sys.argv.index('--out') + 1], 'w'))
    s = rep['summary']
    ex = [r for r in rep['rows'] if r.get('impossible') or r.get('own_change')][:3]
    print(json.dumps({'summary': s, 'examples': [{k: r[k] for k in ('sha', 'author', 'committer', 'floor', 'impossible', 'own_change') if k in r} for r in ex]}, indent=1))
