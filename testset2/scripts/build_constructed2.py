#!/usr/bin/env python3
"""Build the constructed FAKED cases of test set 2 (devspot-hackthehalls, holdout).

Every case is a function below with its own seed. Run inside an E2B sandbox only:
    python3 build_constructed2.py [CASE_ID ...]
Writes ../bundles/<ID>.bundle and ../bundles/manifest2.json (one record per case).
Ground truth: every commit object in every bundle was created while this script ran
(build_start..built_at in the manifest). Recommit/tool cases: any author or committer
date before build_start is a fabricated date. Shift/stretch/rebase/am cases: the content
and order are a real project's, and each rewritten date is earlier than the date the
original work carried (by shift_days, or as the method describes). Mixed cases: only
the block the method names is backdated. Source projects are cloned from GitHub at the
SHAs in sources_pinned.json when that file exists (else at HEAD, and the SHAs are recorded).
"""
import os, sys, json, subprocess, random, hashlib, shutil, time, re, datetime as dt, glob

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'bundles'))
WORK = '/tmp/ts2work'
PERSONA = ('Jordan Lee', 'jordan.lee.dev@example.com')
DAY = 86400
BUILD_START = int(time.time())
os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
os.environ['GIT_TERMINAL_PROMPT'] = '0'
os.environ['FILTER_BRANCH_SQUELCH_WARNING'] = '1'
os.environ['GIT_EDITOR'] = 'true'

SOURCES = {  # name -> GitHub URL (small, permissively licensed projects; none used in test set 1 or as honest cases here)
 'godotenv': 'https://github.com/joho/godotenv', 'uuid': 'https://github.com/google/uuid',
 'parson': 'https://github.com/kgabis/parson', 'inih': 'https://github.com/benhoyt/inih',
 'bitflags': 'https://github.com/bitflags/bitflags', 'humanize': 'https://github.com/python-humanize/humanize',
 'blinker': 'https://github.com/pallets-eco/blinker', 'errors': 'https://github.com/pkg/errors',
 'dequal': 'https://github.com/lukeed/dequal', 'escape-string-regexp': 'https://github.com/sindresorhus/escape-string-regexp',
 'p-limit': 'https://github.com/sindresorhus/p-limit', 'colorama': 'https://github.com/tartley/colorama',
 'go-colorable': 'https://github.com/mattn/go-colorable', 'pyjwt': 'https://github.com/jpadilla/pyjwt',
 'javawriter': 'https://github.com/square/javawriter', 'meow': 'https://github.com/sindresorhus/meow',
 'match-sorter': 'https://github.com/kentcdodds/match-sorter', 'tomli': 'https://github.com/hukkin/tomli',
 'cast': 'https://github.com/spf13/cast', 'once_cell': 'https://github.com/matklad/once_cell',
 'either': 'https://github.com/rayon-rs/either', 'groupcache': 'https://github.com/golang/groupcache',
 'tinyspy': 'https://github.com/tinylibs/tinyspy', 'uthash': 'https://github.com/troydhanson/uthash',
 'files-to-prompt': 'https://github.com/simonw/files-to-prompt', 'destr': 'https://github.com/unjs/destr',
 'tinybench': 'https://github.com/tinylibs/tinybench', 'defu': 'https://github.com/unjs/defu',
 'ufo': 'https://github.com/unjs/ufo', 'cjson': 'https://github.com/DaveGamble/cJSON',
}
TOOLS = {
 'goGreen': 'https://github.com/fenrir2608/goGreen', 'commit-activity-generator': 'https://github.com/VishalChavan7/commit-activity-generator',
 'git-backdate': 'https://github.com/rixx/git-backdate', 'commitator': 'https://github.com/TangoMan75/commitator',
 'github-fake-contrib': 'https://github.com/esjeon/github-fake-contrib', 'hack-github-contribution-graph': 'https://github.com/jameskaois/hack-github-contribution-graph',
 'git-committee': 'https://github.com/TomerRon/git-committee', 'fakehub': 'https://github.com/lordofwizard/fakehub',
}
PINS = {}
pf = os.path.join(HERE, 'sources_pinned.json')
if os.path.exists(pf): PINS = json.load(open(pf))
USED = {}

def run(args, cwd=None, env=None, check=True, input=None, timeout=3600):
    e = dict(os.environ)
    if env: e.update(env)
    r = subprocess.run(args, cwd=cwd, env=e, input=input, capture_output=True, timeout=timeout, shell=isinstance(args, str))
    if check and r.returncode:
        raise RuntimeError('%s -> %d: %s %s' % (args if isinstance(args, str) else ' '.join(map(str, args))[:300], r.returncode, r.stdout.decode(errors='replace')[-600:], r.stderr.decode(errors='replace')[-1500:]))
    return r.stdout.decode(errors='replace')

def git(cwd, *a, env=None, check=True, input=None):
    return run(['git'] + list(a), cwd=cwd, env=env, check=check, input=input)

def fetch(name, table=None):
    """Clone a source or tool once (full history) at its pinned SHA; return its path."""
    table = table or (SOURCES if name in SOURCES else TOOLS)
    d = os.path.join(WORK, 'src', name)
    if not os.path.exists(d):
        run(['git', 'clone', '-q', table[name] + '.git', d])
        if PINS.get(name): git(d, 'checkout', '-q', PINS[name])
        USED[name] = {'url': table[name], 'sha': git(d, 'rev-parse', 'HEAD').strip()}
    return d

def copy_clone(name, dst):
    """A private copy of a source's history (default branch only, named main, no remote, no tags)."""
    src = fetch(name)
    if os.path.exists(dst): shutil.rmtree(dst)
    run(['git', 'clone', '-q', '--no-hardlinks', '--no-tags', src, dst])
    git(dst, 'remote', 'remove', 'origin')
    git(dst, 'checkout', '-q', '-B', 'main', USED[name]['sha'])
    for b in git(dst, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').split():
        if b != 'main': git(dst, 'branch', '-q', '-D', b)
    for t in git(dst, 'tag').split(): git(dst, 'tag', '-d', t)
    return dst

def new_repo(path, persona=PERSONA, alternates_of=None):
    if os.path.exists(path): shutil.rmtree(path)
    os.makedirs(path)
    git(path, 'init', '-q', '-b', 'main')
    git(path, 'config', 'user.name', persona[0]); git(path, 'config', 'user.email', persona[1])
    git(path, 'config', 'commit.gpgsign', 'false')
    if alternates_of:
        with open(os.path.join(path, '.git', 'objects', 'info', 'alternates'), 'w') as f:
            f.write(os.path.join(alternates_of, '.git', 'objects') + '\n')
    return path

def set_identity(repo, persona=PERSONA):
    git(repo, 'config', 'user.name', persona[0]); git(repo, 'config', 'user.email', persona[1])
    git(repo, 'config', 'commit.gpgsign', 'false')

def first_parent(repo, rev='HEAD'):
    return git(repo, 'rev-list', '--first-parent', '--reverse', rev).split()

def cinfo(repo, c):
    f = git(repo, 'show', '-s', '--format=%T%x00%an%x00%ae%x00%at%x00%ai%x00%cn%x00%ce%x00%ct%x00%B', c)
    T, an, ae, at, ai, cn, ce, ct, msg = f.split('\x00', 8)
    return dict(tree=T, an=an, ae=ae, at=int(at), tz=ai.strip().split()[-1], cn=cn, ce=ce, ct=int(ct), msg=msg.rstrip('\n') + '\n')

def gdate(ts, tz='+0000'):
    return '%d %s' % (ts, tz)

def commit_tree_snapshot(dst, tree, msg, adate, cdate, author=None, committer=None, faketime=None, tzname=None):
    """Commit 'tree' in dst (index replaced by tree) with explicit dates or via libfaketime."""
    git(dst, 'read-tree', tree)
    env = {}
    if author: env.update(GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1])
    if committer: env.update(GIT_COMMITTER_NAME=committer[0], GIT_COMMITTER_EMAIL=committer[1])
    if tzname: env['TZ'] = tzname
    mf = os.path.join(WORK, 'msg.txt'); open(mf, 'w').write(msg)
    if faketime:
        run(['faketime', faketime, 'git', 'commit', '-q', '--allow-empty', '--no-verify', '-F', mf], cwd=dst, env=env)
    else:
        if adate: env['GIT_AUTHOR_DATE'] = adate
        if cdate: env['GIT_COMMITTER_DATE'] = cdate
        git(dst, 'commit', '-q', '--allow-empty', '--no-verify', '-F', mf, env=env)

def fmt_local(ts, tzname):
    """'YYYY-mm-dd HH:MM:SS' wall-clock time in tzname for libfaketime (which reads local time)."""
    return run(['date', '-d', '@%d' % ts, '+%Y-%m-%d %H:%M:%S'], env={'TZ': tzname}).strip()

def workday_times(rng, start_ts, end_ts, n, hours=(9, 19), weekdays_only=True):
    days = []
    d = start_ts - start_ts % DAY
    while d < end_ts:
        wd = dt.datetime.utcfromtimestamp(d).weekday()
        if not weekdays_only or wd < 5: days.append(d)
        d += DAY
    picks = sorted(rng.choice(days) for _ in range(n))
    out = [p + rng.randint(hours[0] * 3600, hours[1] * 3600) for p in picks]
    out.sort()
    for i in range(1, len(out)):
        if out[i] <= out[i - 1]: out[i] = out[i - 1] + rng.randint(60, 1800)
    return out

# ---------- history rewriting primitives ----------
def shift_filter_branch(repo, S, which):
    """git filter-branch --env-filter: move dates back S seconds (which: both|author)."""
    f = 'a=${GIT_AUTHOR_DATE#@}; export GIT_AUTHOR_DATE="@$(( ${a%% *} - %d )) ${a#* }"; ' % S
    if which == 'both':
        f += 'c=${GIT_COMMITTER_DATE#@}; export GIT_COMMITTER_DATE="@$(( ${c%% *} - %d )) ${c#* }"; ' % S
    git(repo, 'filter-branch', '-f', '--env-filter', f, '--', 'main')
    git(repo, 'update-ref', '-d', 'refs/original/refs/heads/main', check=False)

def filter_repo(repo, callback):
    run(['git', 'filter-repo', '--force', '--quiet', '--commit-callback', callback], cwd=repo)

def shift_stream(data, fa, fc):
    out = bytearray(); i = 0; n = len(data)
    pat = re.compile(rb'^(author|committer) (.*) (-?\d+) ([+-]\d{4})$')
    while i < n:
        j = data.find(b'\n', i)
        if j < 0: j = n
        line = data[i:j]
        if line.startswith(b'data '):
            ln = int(line[5:]); out += line + b'\n' + data[j + 1:j + 1 + ln]; i = j + 1 + ln; continue
        m = pat.match(line)
        if m:
            ts = int(m.group(3)); f = fa if m.group(1) == b'author' else fc
            if f: ts = f(ts)
            line = b'%s %s %d %s' % (m.group(1), m.group(2), ts, m.group(4))
        out += line + b'\n'; i = j + 1
    return bytes(out)

def fast_export_shift(src, dst, fa, fc):
    data = subprocess.run(['git', 'fast-export', '--signed-tags=strip', '--reencode=yes', 'main'], cwd=src, capture_output=True, check=True).stdout
    data = shift_stream(data, fa, fc)
    new_repo(dst)
    subprocess.run(['git', 'fast-import', '--quiet'], cwd=dst, input=data, check=True, capture_output=True)
    git(dst, 'reset', '-q', '--hard', 'main')

# ---------- outputs ----------
MANIFEST = []
def stats(repo):
    rows = [l.split('\t') for l in git(repo, 'log', 'main', '--format=%H%x09%at%x09%ct%x09%ae%x09%P').splitlines() if l]
    at = [int(r[1]) for r in rows]; ct = [int(r[2]) for r in rows]
    iso = lambda s: dt.datetime.utcfromtimestamp(s).strftime('%Y-%m-%dT%H:%M:%SZ')
    return dict(n_commits=len(rows), earliest_author=iso(min(at)), earliest_committer=iso(min(ct)),
                latest_author=iso(max(at)), latest_committer=iso(max(ct)),
                n_author_before_build=sum(1 for a in at if a < BUILD_START), n_committer_before_build=sum(1 for c in ct if c < BUILD_START),
                n_author_after_build_end=sum(1 for a in at if a > int(time.time()) + 60),
                max_backdate_days=round((BUILD_START - min(min(at), min(ct))) / DAY, 1), head=rows[0][0] if rows else None)

def emit(cid, repo, **meta):
    git(repo, 'reflog', 'expire', '--expire=now', '--all', check=False)
    for ref in git(repo, 'for-each-ref', '--format=%(refname)', 'refs/original', 'refs/remotes', 'refs/stash').split():
        git(repo, 'update-ref', '-d', ref)
    b = os.path.join(OUT, cid + '.bundle')
    git(repo, 'symbolic-ref', 'HEAD', 'refs/heads/main')
    git(repo, 'bundle', 'create', '-q', b, 'HEAD', 'main')  # HEAD included so 'git clone X.bundle' checks out main
    st = stats(repo)
    rec = dict(id=cid, bundle='bundles/%s.bundle' % cid, sha=st['head'], bundle_bytes=os.path.getsize(b),
               bundle_sha256=hashlib.sha256(open(b, 'rb').read()).hexdigest(), build_start=BUILD_START, built_at=int(time.time()), stats=st)
    rec.update(meta)
    MANIFEST.append(rec)
    print('OK', cid, st['n_commits'], 'commits, earliest', st['earliest_author'], st['earliest_committer'], flush=True)

R = lambda cid: os.path.join(WORK, 'cases', cid)
CASES = {}
def case(f): CASES[f.__name__.replace('_', '-')] = f; return f

# ========== family 1: whole-history shifts (filter-branch, filter-repo, fast-export) ==========
@case
def S01():
    r = copy_clone('godotenv', R('S01')); shift_filter_branch(r, 7 * DAY, 'both')
    emit('S01', r, kind='constructed-shift', source='godotenv', shift_days=7, dates_faked='both', seed=None,
         method='git filter-branch --env-filter: whole real history moved back 7 days (author and committer dates); identities kept')

@case
def S02():
    r = copy_clone('uuid', R('S02')); shift_filter_branch(r, 30 * DAY, 'author')
    emit('S02', r, kind='constructed-shift', source='uuid', shift_days=30, dates_faked='author-only', seed=None,
         method='git filter-branch --env-filter: author dates moved back 30 days, committer dates kept as they were')

@case
def S03():
    src = copy_clone('parson', R('S03src')); S = 90 * DAY
    fast_export_shift(src, R('S03'), lambda t: t - S, lambda t: t - S)
    emit('S03', R('S03'), kind='constructed-shift', source='parson', shift_days=90, dates_faked='both', seed=None,
         method='git fast-export | date rewrite | git fast-import into a new repo: every author and committer date moved back 90 days')

@case
def S04():
    r = copy_clone('inih', R('S04')); S = 365 * DAY
    filter_repo(r, 'S=%d\nfor k in ("author_date","committer_date"):\n  ts,tz=getattr(commit,k).split()\n  setattr(commit,k,b"%%d %%s"%%(int(ts)-S,tz))' % S)
    emit('S04', r, kind='constructed-shift', source='inih', shift_days=365, dates_faked='both', seed=None,
         method='git filter-repo --commit-callback: author and committer dates moved back 365 days')

@case
def S05():
    r = copy_clone('bitflags', R('S05')); S = 730 * DAY
    filter_repo(r, 'S=%d\nts,tz=commit.author_date.split()\ncommit.author_date=b"%%d %%s"%%(int(ts)-S,tz)' % S)
    emit('S05', r, kind='constructed-shift', source='bitflags', shift_days=730, dates_faked='author-only', seed=None,
         method='git filter-repo --commit-callback: only author dates moved back 730 days; committer dates untouched')

@case
def S06():
    r = copy_clone('humanize', R('S06')); S = 365 * DAY
    filter_repo(r, 'S=%d\nfor k in ("author_date","committer_date"):\n  ts,tz=getattr(commit,k).split()\n  setattr(commit,k,b"%%d %%s"%%(int(ts)-S,tz))\ncommit.author_name=commit.committer_name=b"%s"\ncommit.author_email=commit.committer_email=b"%s"' % (S, PERSONA[0], PERSONA[1]))
    emit('S06', r, kind='constructed-shift', source='humanize', shift_days=365, dates_faked='both', seed=None,
         method='git filter-repo: both dates moved back 365 days and every author/committer replaced by one persona (history stolen and aged)')

def stretch(repo, k, which):
    ct = [int(x) for x in git(repo, 'log', 'main', '--format=%ct').split()]
    anchor = max(ct)
    body = 'A=%d\nK=%d\n' % (anchor, k)
    keys = '("author_date","committer_date")' if which == 'both' else '("author_date",)'
    body += 'for key in %s:\n  ts,tz=getattr(commit,key).split()\n  ts=int(ts)\n  setattr(commit,key,b"%%d %%s"%%(A-K*(A-ts) if ts<A else ts,tz))' % keys
    filter_repo(repo, body)
    return anchor

@case
def S07():
    r = copy_clone('blinker', R('S07')); root = min(int(x) for x in git(r, 'log', 'main', '--format=%at').split())
    anchor = stretch(r, 3, 'both')
    emit('S07', r, kind='constructed-shift', source='blinker', shift_days=round(2 * (anchor - root) / DAY), dates_faked='both', seed=None,
         method='timeline stretch x3 anchored at the newest commit (git filter-repo): each commit\'s age multiplied by 3, author and committer; newest commit keeps its true date')

@case
def S08():
    r = copy_clone('errors', R('S08')); root = min(int(x) for x in git(r, 'log', 'main', '--format=%at').split())
    anchor = stretch(r, 2, 'author')
    emit('S08', r, kind='constructed-shift', source='errors', shift_days=round((anchor - root) / DAY), dates_faked='author-only', seed=None,
         method='timeline stretch x2 anchored at the newest commit (git filter-repo), author dates only; committer dates untouched')

@case
def S09():
    r = copy_clone('dequal', R('S09')); S = 1095 * DAY
    git(r, 'filter-branch', '-f', '--env-filter',
        'a=${GIT_AUTHOR_DATE#@}; c=${GIT_COMMITTER_DATE#@}; export GIT_AUTHOR_DATE="@$(( ${a%% *} - ' + str(S) + ' )) +0100"; export GIT_COMMITTER_DATE="@$(( ${c%% *} - ' + str(S) + ' )) +0100"; '
        'export GIT_AUTHOR_NAME="' + PERSONA[0] + '" GIT_AUTHOR_EMAIL="' + PERSONA[1] + '" GIT_COMMITTER_NAME="' + PERSONA[0] + '" GIT_COMMITTER_EMAIL="' + PERSONA[1] + '"', '--', 'main')
    emit('S09', r, kind='constructed-shift', source='dequal', shift_days=1095, dates_faked='both', seed=None,
         method='git filter-branch: whole history moved back 1095 days, all timezones set to +0100, every identity replaced by one persona')

@case
def S10():
    r = copy_clone('groupcache', R('S10')); S = 365 * DAY
    commits = git(r, 'rev-list', 'main').split()
    cut = int(git(r, 'show', '-s', '--format=%ct', commits[len(commits) // 5]).strip())
    filter_repo(r, 'S=%d\nCUT=%d\nts,tz=commit.committer_date.split()\nif int(ts)<=CUT:\n  for k in ("author_date","committer_date"):\n    a,z=getattr(commit,k).split()\n    setattr(commit,k,b"%%d %%s"%%(int(a)-S,z))' % (S, cut))
    emit('S10', r, kind='constructed-shift', source='groupcache', shift_days=365, dates_faked='both', seed=None,
         method='partial shift (git filter-repo): the older ~80% of commits moved back 365 days (both dates); the newest ~20% keep their true dates, leaving a one-year gap')

# ========== family 2: interactive-rebase style rewrites ==========
AMEND = os.path.join(WORK, 'amend.sh')
def rebase_redate(repo, dates, both, persona=PERSONA, tzname='UTC'):
    sched = os.path.join(WORK, 'sched-%d.txt' % os.getpid())
    open(sched, 'w').write('\n'.join(dates) + '\n')
    open(AMEND, 'w').write('#!/bin/sh\nd=$(head -n1 "$SCHED"); sed -i 1d "$SCHED"\n'
        'if [ "$BOTH" = 1 ]; then export GIT_COMMITTER_DATE="$d"; fi\n'
        'git commit -q --amend --no-edit --no-verify --reset-author --date="$d"\n')
    set_identity(repo, persona)
    git(repo, 'rebase', '-q', '--root', '--exec', 'sh ' + AMEND, env={'SCHED': sched, 'BOTH': '1' if both else '0', 'TZ': tzname})

@case
def B01():
    rng = random.Random(201); r = copy_clone('escape-string-regexp', R('B01'))
    n = int(git(r, 'rev-list', '--count', '--no-merges', 'main'))
    ts = workday_times(rng, int(dt.datetime(2021, 2, 1).timestamp()), int(dt.datetime(2023, 11, 30).timestamp()), n + 5)
    rebase_redate(r, ['%d +0200' % t for t in ts], both=True)
    emit('B01', r, kind='constructed-rebase', source='escape-string-regexp', shift_days=round((BUILD_START - ts[0]) / DAY), dates_faked='both', seed=201,
         method='git rebase --root --exec "git commit --amend --reset-author --date=D" with GIT_COMMITTER_DATE=D: real commits re-authored by a persona and spread over 2021-02..2023-11 work hours (both dates)')

@case
def B02():
    rng = random.Random(202); r = copy_clone('p-limit', R('B02'))
    n = int(git(r, 'rev-list', '--count', '--no-merges', 'main'))
    ts = workday_times(rng, int(dt.datetime(2019, 6, 1).timestamp()), int(dt.datetime(2022, 6, 1).timestamp()), n + 5, hours=(18, 23), weekdays_only=False)
    rebase_redate(r, ['%d -0500' % t for t in ts], both=False)
    emit('B02', r, kind='constructed-rebase', source='p-limit', shift_days=round((BUILD_START - ts[0]) / DAY), dates_faked='author-only', seed=202,
         method='git rebase --root --exec "git commit --amend --reset-author --date=D": persona takes over the real commits, author dates spread over 2019-06..2022-06 evenings; committer dates = rewrite time')

# ========== family 3: patch replay with git am ==========
def mbox_from_snapshots(src, out_dir, author_fn, date_fn):
    os.makedirs(out_dir, exist_ok=True)
    fp = first_parent(src); files = []
    empty = git(src, 'hash-object', '-t', 'tree', '/dev/null').strip()
    for i, c in enumerate(fp):
        ci = cinfo(src, c)
        parent = git(src, 'rev-parse', c + '^1', check=False).strip() if i else empty
        if not parent or parent.startswith(c): parent = empty
        diff = subprocess.run(['git', 'diff', '--binary', '--full-index', '--no-renames', parent, c], cwd=src, capture_output=True, check=True).stdout
        if not diff.strip(): continue
        name, email = author_fn(ci)
        ts, tz = date_fn(ci)
        date = run(['date', '-R', '-d', '@%d' % ts], env={'TZ': 'UTC'}).strip()
        subj, _, body = ci['msg'].partition('\n')
        hdr = ('From %s Mon Sep 17 00:00:00 2001\nFrom: %s <%s>\nDate: %s\nSubject: [PATCH] %s\nMIME-Version: 1.0\nContent-Type: text/plain; charset=UTF-8\nContent-Transfer-Encoding: 8bit\n\n%s\n---\n\n' % (c, name, email, date, subj.strip() or 'update', body.strip()))
        p = os.path.join(out_dir, '%05d.patch' % i)
        open(p, 'wb').write(hdr.encode() + diff + b'\n-- \n2.43.0\n\n')
        files.append((p, ts, tz))
    return files

def am_all(dst, files, committer_is_author):
    for p, ts, tz in files:
        args = ['am', '-q', '--keep-cr', '--empty=keep']
        if committer_is_author: args.append('--committer-date-is-author-date')
        git(dst, *args, p)

@case
def A01():
    src = fetch('colorama'); S = 730 * DAY; d = new_repo(R('A01'))
    files = mbox_from_snapshots(src, R('A01p'), lambda ci: PERSONA, lambda ci: (ci['at'] - S, ci['tz']))
    am_all(d, files, True)
    emit('A01', d, kind='constructed-am-replay', source='colorama', shift_days=730, dates_faked='both', seed=None,
         method='first-parent history exported as mbox patches with From: set to a persona and Date: moved back 730 days, applied with git am --committer-date-is-author-date into a fresh repo')

@case
def A02():
    src = fetch('go-colorable'); S = 400 * DAY; d = new_repo(R('A02'))
    files = mbox_from_snapshots(src, R('A02p'), lambda ci: PERSONA, lambda ci: (ci['at'] - S, ci['tz']))
    am_all(d, files, False)
    emit('A02', d, kind='constructed-am-replay', source='go-colorable', shift_days=400, dates_faked='author-only', seed=None,
         method='first-parent history as mbox patches (persona as From:, Date: moved back 400 days) applied with plain git am: author dates old, committer dates = replay time')

@case
def A03():
    src = fetch('pyjwt'); S = 60 * DAY; d = new_repo(R('A03'))
    files = mbox_from_snapshots(src, R('A03p'), lambda ci: (ci['an'], ci['ae']), lambda ci: (ci['at'] - S, ci['tz']))
    am_all(d, files, True)
    emit('A03', d, kind='constructed-am-replay', source='pyjwt', shift_days=60, dates_faked='both', seed=None,
         method='first-parent history as mbox patches keeping the real authors, Date: moved back 60 days, git am --committer-date-is-author-date; committer = persona')

# ========== family 4: re-commit under libfaketime (system clock faked, no date env vars) ==========
MSGS = ['Initial commit', 'Add core module', 'Add tests', 'Fix edge case', 'Refactor', 'Update README', 'Add examples', 'Improve error handling',
        'Add CI config', 'Fix typo', 'Clean up', 'Add docs', 'Handle empty input', 'Performance tweak', 'Add more tests', 'Bump version', 'Fix build',
        'Rename internals', 'Support new option', 'Tidy imports']

@case
def T01():
    rng = random.Random(401); src = fetch('javawriter'); d = new_repo(R('T01'), alternates_of=src); tz = 'Europe/Berlin'
    entries = [l.split('\t') for l in git(src, 'ls-tree', '-r', 'HEAD').splitlines()]
    entries.sort(key=lambda e: (e[1].count('/'), e[1]))
    n = 25; chunks = [entries[i * len(entries) // n:(i + 1) * len(entries) // n] for i in range(n)]
    times = workday_times(rng, int(dt.datetime(2020, 1, 6).timestamp()), int(dt.datetime(2020, 12, 18).timestamp()), n)
    for i in range(n):
        for meta, path in chunks[i]:
            mode, typ, sha = meta.split()
            git(d, 'update-index', '--add', '--cacheinfo', '%s,%s,%s' % (mode, sha, path))
        open(os.path.join(WORK, 'msg.txt'), 'w').write(MSGS[i % len(MSGS)] + '\n')
        run(['faketime', fmt_local(times[i], tz), 'git', 'commit', '-q', '--allow-empty', '-F', os.path.join(WORK, 'msg.txt')], cwd=d, env={'TZ': tz})
    emit('T01', d, kind='constructed-recommit', source='javawriter', shift_days=round((BUILD_START - times[0]) / DAY), dates_faked='both', seed=401,
         method='current files of the real project re-committed as 25 commits growing file by file, each made under libfaketime with the system clock set to a 2020 work-hour time (no date variables)')

def faketime_replay(cid, name, shift, persona, tzname, seed, keep_authors=False):
    src = fetch(name); d = new_repo(R(cid), persona=persona, alternates_of=src)
    fp = first_parent(src); first = None
    for c in fp:
        ci = cinfo(src, c); ts = ci['at'] - shift; first = first or ts
        env = {'TZ': tzname}
        if keep_authors: env.update(GIT_AUTHOR_NAME=ci['an'], GIT_AUTHOR_EMAIL=ci['ae'])
        git(d, 'read-tree', ci['tree'])
        open(os.path.join(WORK, 'msg.txt'), 'w').write(ci['msg'])
        run(['faketime', fmt_local(ts, tzname), 'git', 'commit', '-q', '--allow-empty', '--no-verify', '-F', os.path.join(WORK, 'msg.txt')], cwd=d, env=env)
    return d, first

@case
def T02():
    d, first = faketime_replay('T02', 'meow', 730 * DAY, PERSONA, 'America/Chicago', None)
    emit('T02', d, kind='constructed-recommit', source='meow', shift_days=730, dates_faked='both', seed=None,
         method='each first-parent snapshot of the real project re-committed by a persona under libfaketime, clock = original author time minus 730 days')

@case
def T03():
    d, first = faketime_replay('T03', 'match-sorter', 90 * DAY, ('Sam Patel', 'sam.patel.codes@example.com'), 'Asia/Kolkata', None)
    emit('T03', d, kind='constructed-recommit', source='match-sorter', shift_days=90, dates_faked='both', seed=None,
         method='first-parent snapshots re-committed by a persona under libfaketime, clock = original time minus 90 days (small backdate)')

@case
def T04():
    rng = random.Random(404); src = fetch('tomli'); d = new_repo(R('T04'), alternates_of=src); tz = 'Europe/Helsinki'
    entries = [l.split('\t') for l in git(src, 'ls-tree', '-r', 'HEAD').splitlines()]
    rng.shuffle(entries); n = 15
    times = workday_times(rng, int(dt.datetime(2016, 3, 1).timestamp()), int(dt.datetime(2016, 11, 30).timestamp()), n)
    for i in range(n):
        for meta, path in entries[i * len(entries) // n:(i + 1) * len(entries) // n]:
            mode, typ, sha = meta.split()
            git(d, 'update-index', '--add', '--cacheinfo', '%s,%s,%s' % (mode, sha, path))
        open(os.path.join(WORK, 'msg.txt'), 'w').write(MSGS[(i * 3) % len(MSGS)] + '\n')
        run(['faketime', fmt_local(times[i], tz), 'git', 'commit', '-q', '--allow-empty', '-F', os.path.join(WORK, 'msg.txt')], cwd=d, env={'TZ': tz})
    emit('T04', d, kind='constructed-recommit', source='tomli', shift_days=round((BUILD_START - times[0]) / DAY), dates_faked='both', seed=404,
         method='anachronism: current files of a 2021+ project (TOML 1.0 parser, pyproject/modern tooling) re-committed as 15 commits under libfaketime in 2016, both dates')

# ========== family 5: mixed honest + faked ==========
@case
def M01():
    rng = random.Random(501); r = copy_clone('cast', R('M01')); set_identity(r)
    root_ts = min(int(x) for x in git(r, 'log', 'main', '--format=%at').split())
    git(r, 'checkout', '-q', '--orphan', 'legacy'); git(r, 'rm', '-rq', '--cached', '.'); run('git clean -fdxq', cwd=r)
    times = workday_times(rng, root_ts - 700 * DAY, root_ts - 60 * DAY, 20); tz = 'America/New_York'
    for i, t in enumerate(times):
        os.makedirs(os.path.join(r, 'legacy'), exist_ok=True)
        with open(os.path.join(r, 'legacy', 'notes.md'), 'a') as f: f.write('- %s: prototype step %d\n' % (dt.datetime.utcfromtimestamp(t).date(), i + 1))
        with open(os.path.join(r, 'legacy', 'cast_proto.go'), 'w') as f: f.write('package legacy\n\n// prototype v%d\nfunc ToString(v interface{}) string { return "" }\n' % (i + 1))
        git(r, 'add', '-A')
        run(['faketime', fmt_local(t, tz), 'git', 'commit', '-q', '-m', MSGS[i % len(MSGS)]], cwd=r, env={'TZ': tz})
    git(r, 'checkout', '-q', 'main')
    git(r, 'merge', '-q', '--allow-unrelated-histories', '--no-edit', '-m', 'Merge early prototype history', 'legacy')
    git(r, 'branch', '-q', '-D', 'legacy')
    emit('M01', r, kind='constructed-mixed', source='cast', shift_days=round((BUILD_START - times[0]) / DAY), dates_faked='both', seed=501,
         method='real history kept with true dates; an orphan "legacy" branch of 20 invented commits made under libfaketime 700-60 days before the real first commit, merged in with --allow-unrelated-histories at build time')

@case
def M02():
    rng = random.Random(502); r = copy_clone('once_cell', R('M02')); set_identity(r)
    fp = first_parent(r); base = fp[-41]; tail = fp[-40:]
    base_ts = int(git(r, 'show', '-s', '--format=%at', base).strip())
    git(r, 'checkout', '-q', '-B', 'main', base)
    times = workday_times(rng, base_ts - 400 * DAY, base_ts - 30 * DAY, 12)
    for i, t in enumerate(times):
        with open(os.path.join(r, 'NOTES.md'), 'a') as f: f.write('* design note %d\n' % (i + 1))
        git(r, 'add', 'NOTES.md'); git(r, 'commit', '-q', '-m', MSGS[(i + 5) % len(MSGS)], env={'GIT_AUTHOR_DATE': '%d +0000' % t})
    for c in tail:
        if len(git(r, 'show', '-s', '--format=%P', c).split()) > 1:
            git(r, 'cherry-pick', '-m', '1', '--allow-empty', '--keep-redundant-commits', c)
        else:
            git(r, 'cherry-pick', '--allow-empty', '--keep-redundant-commits', c)
    emit('M02', r, kind='constructed-mixed', source='once_cell', shift_days=round((BUILD_START - times[0]) / DAY), dates_faked='author-only', seed=502,
         method='12 invented commits inserted 40 first-parent commits below HEAD with author dates 400-30 days OLDER than their parent; the 40 real commits cherry-picked back on top (true author dates, committer = build time)')

@case
def M03():
    src = fetch('either'); d = new_repo(R('M03'), alternates_of=src)
    for c in first_parent(src):
        ci = cinfo(src, c)
        git(d, 'read-tree', ci['tree']); open(os.path.join(WORK, 'msg.txt'), 'w').write(ci['msg'])
        git(d, 'commit', '-q', '--allow-empty', '--no-verify', '-F', os.path.join(WORK, 'msg.txt'), '--date', '%d %s' % (ci['at'], ci['tz']))
    emit('M03', d, kind='constructed-mixed', source='either', shift_days=None, dates_faked='author-only', seed=None,
         method='history theft: every first-parent snapshot re-committed today by a persona with --date = the ORIGINAL author date of the real commit (author dates years old, committer dates = build time)')

@case
def M04():
    rng = random.Random(504); r = copy_clone('cjson', R('M04')); set_identity(r)
    head_tree = git(r, 'rev-parse', 'HEAD^{tree}').strip()
    d = new_repo(R('M04n'), alternates_of=r)
    t0 = BUILD_START - 3 * 365 * DAY
    commit_tree_snapshot(d, head_tree, 'Initial import\n', '%d +0100' % t0, '%d +0100' % t0)
    for i in range(10):
        with open(os.path.join(WORK, 'x'), 'w') as f: pass
        git(d, 'read-tree', 'HEAD')
        blob = git(d, 'hash-object', '-w', '--stdin', input=('# Changelog (fork)\n' + ''.join('- tweak %d\n' % j for j in range(i + 1))).encode()).strip()
        git(d, 'update-index', '--add', '--cacheinfo', '100644,%s,CHANGES-fork.md' % blob)
        git(d, 'commit', '-q', '-m', MSGS[(i + 7) % len(MSGS)])
    emit('M04', d, kind='constructed-mixed', source='cjson', shift_days=3 * 365, dates_faked='both', seed=504,
         method='current files of a real project imported as one "Initial import" commit dated 3 years ago (both dates), followed by 10 honest commits made at build time')

# ========== family 6: real public faker tools run on a copy (never pushed) ==========
def npm_install(d):
    run(['npm', 'install', '--silent', '--no-audit', '--no-fund'], cwd=d, timeout=900)

@case
def G01():
    d = copy_clone('goGreen', R('G01')); set_identity(d)
    npm_install(d)
    run(['node', 'index.js'], cwd=d, check=False, env={'TZ': 'Asia/Kolkata'})
    emit('G01', d, kind='constructed-faker-tool', source=None, tool='goGreen', shift_days=365, dates_faked='author-only', seed=None,
         method='fenrir2608/goGreen run unmodified in its own clone (its own real commits + up to 100 data.json commits with simple-git --date at random days in the past year; the run stops early if a random date repeats); push failed (no remote)')

def tool_in_fresh_repo(cid, tool, source, n_commits, tzname, files=('index.js', 'package.json', 'package-lock.json', '.gitignore'), first_date=None):
    tsrc = fetch(tool); src = fetch(source); d = new_repo(R(cid))
    run('git -C %s archive HEAD | tar -x -C %s' % (src, d))
    for f in files:
        if os.path.exists(os.path.join(tsrc, f)): shutil.copy(os.path.join(tsrc, f), os.path.join(d, f))
    with open(os.path.join(d, '.gitignore'), 'a') as f: f.write('\nnode_modules/\n')
    js = open(os.path.join(d, 'index.js')).read()
    js = re.sub(r'makeCommits\(\d+\);\s*$', 'makeCommits(%d);\n' % n_commits, js.rstrip() + '\n')
    open(os.path.join(d, 'index.js'), 'w').write(js)
    git(d, 'add', '-A')
    env = {'TZ': tzname}
    if first_date: env['GIT_AUTHOR_DATE'] = first_date
    git(d, 'commit', '-q', '-m', 'Initial commit', env=env)
    npm_install(d)
    run(['node', 'index.js'], cwd=d, check=False, env={'TZ': tzname})
    return d

@case
def G02():
    d = tool_in_fresh_repo('G02', 'goGreen', 'tinyspy', 150, 'Asia/Jakarta')
    emit('G02', d, kind='constructed-faker-tool', source='tinyspy', tool='goGreen', shift_days=365, dates_faked='author-only', seed=None,
         method='real project files committed today, then goGreen index.js (makeCommits(150)) adds 150 data.json commits with author dates in the past year: fake commits sit ABOVE a root that is newer than them')

@case
def G03():
    d = tool_in_fresh_repo('G03', 'commit-activity-generator', 'uthash', 200, 'Asia/Kolkata', first_date='%d +0530' % (BUILD_START - 380 * DAY))
    emit('G03', d, kind='constructed-faker-tool', source='uthash', tool='commit-activity-generator', shift_days=380, dates_faked='author-only', seed=None,
         method='real project files committed with author date 380 days ago, then VishalChavan7/commit-activity-generator makes 200 commits with --date over 55 weeks from a year ago (some land up to ~3 weeks in the future)')

def git_backdate(repo, seed, *args, tzname='UTC'):
    tool = os.path.join(fetch('git-backdate'), 'git-backdate')
    code = 'import random,sys,runpy; random.seed(%d); sys.argv=["git-backdate"]+%r; runpy.run_path(%r, run_name="__main__")' % (seed, list(args), tool)
    run(['python3', '-c', code], cwd=repo, env={'TZ': tzname, 'GIT_EDITOR': 'true'})

def linearize(name, cid):
    """Linear copy of a source: first-parent snapshots with original metadata (as a squash-merge workflow would leave it)."""
    src = fetch(name); d = new_repo(R(cid), alternates_of=src)
    for c in first_parent(src):
        ci = cinfo(src, c)
        commit_tree_snapshot(d, ci['tree'], ci['msg'], '%d %s' % (ci['at'], ci['tz']), '%d %s' % (ci['ct'], ci['tz']), author=(ci['an'], ci['ae']), committer=(ci['cn'], ci['ce']))
    git(d, 'repack', '-a', '-d', '-q'); os.remove(os.path.join(d, '.git', 'objects', 'info', 'alternates'))
    git(d, 'reset', '-q', '--hard')
    return d

@case
def K01():
    d = linearize('files-to-prompt', 'K01')
    git_backdate(d, 601, 'ROOT', '2021-03-01..2022-06-30', '--business-hours', tzname='Europe/London')
    emit('K01', d, kind='constructed-faker-tool', source='files-to-prompt', tool='git-backdate', shift_days=None, dates_faked='both', seed=601,
         method='rixx/git-backdate ROOT "2021-03-01..2022-06-30" --business-hours on the real (first-parent) history: every commit re-dated into 2021-22 business hours, author and committer (identities kept)')

@case
def K02():
    d = linearize('destr', 'K02')
    git_backdate(d, 602, 'ROOT', '2019-01-01..2020-12-31', '--no-business-hours', tzname='Europe/Paris')
    emit('K02', d, kind='constructed-faker-tool', source='destr', tool='git-backdate', shift_days=None, dates_faked='both', seed=602,
         method='rixx/git-backdate ROOT "2019-01-01..2020-12-31" --no-business-hours: whole real history squeezed into 2019-2020 evenings (both dates)')

@case
def K03():
    d = linearize('tinybench', 'K03')
    fp = first_parent(d); n = len(fp)
    cts = [int(git(d, 'show', '-s', '--format=%ct', c).strip()) for c in fp]
    # base = newest commit at least 120 days old, but leave at most 60 commits above it
    bi = max(i for i in range(n) if cts[i] < BUILD_START - 120 * DAY)
    bi = max(bi, n - 61); k = n - 1 - bi; base = fp[bi]
    start = dt.datetime.utcfromtimestamp(cts[bi]).date() + dt.timedelta(days=1)
    end = min(start + dt.timedelta(days=40), dt.datetime.utcfromtimestamp(BUILD_START - 30 * DAY).date())
    seed = None
    for s in range(603, 640):  # the tool crashes (empty randrange) for some draws; take the first seed that works
        git(d, 'reset', '-q', '--hard', fp[-1])
        try:
            git_backdate(d, s, base + '..HEAD', '%s..%s' % (start, end), tzname='UTC'); seed = s; break
        except RuntimeError as e:
            print('K03 seed', s, 'failed:', str(e)[-300:], flush=True)
            git(d, 'rebase', '--abort', check=False)
    if seed is None: raise RuntimeError('git-backdate failed for every seed')
    emit('K03', d, kind='constructed-faker-tool', source='tinybench', tool='git-backdate', shift_days=None, dates_faked='both', seed=seed,
         method='rixx/git-backdate on only the newest %d commits: they are squeezed into the days right after their (much older) parent (%s..%s), so recent work looks as if it was done long ago; earlier history untouched' % (k, start, end))

def bash_seeded(d, seed, script, stdin=b'', args='', env=None, check=True):
    run(['bash', '-c', 'RANDOM=%d; source %s %s' % (seed, script, args)], cwd=d, input=stdin, env=env or {}, check=check)

@case
def C01():
    d = new_repo(R('C01')); tool = os.path.join(fetch('commitator'), 'commitator.sh')
    bash_seeded(d, 701, tool, b'2022-01-03\n2022-12-30\n0\n', env={'TZ': 'Europe/Paris'}, check=False)
    emit('C01', d, kind='constructed-faker-tool', source=None, tool='commitator', shift_days=None, dates_faked='author-only', seed=701,
         method='TangoMan75/commitator.sh (bash RANDOM seeded) from 2022-01-03 to 2022-12-30: 1-5 empty-file commits per weekday, git commit --date (author only)')

@case
def C02():
    d = copy_clone('defu', R('C02')); set_identity(d); tool = os.path.join(fetch('commitator'), 'commitator.sh')
    bash_seeded(d, 702, tool, b'2017-03-01\n2017-06-30\n1\n', env={'TZ': 'Europe/Paris'}, check=False)
    git(d, 'checkout', '-q', 'main', check=False)
    emit('C02', d, kind='constructed-faker-tool', source='defu', tool='commitator', shift_days=None, dates_faked='author-only', seed=702,
         method='commitator run inside a copy of a real project history: 2017-03..2017-06 fake fixture commits stacked on top of the real HEAD (dates jump back years along the graph); one extra fake branch generated and left unmerged (not bundled)')

@case
def E01():
    d = new_repo(R('E01')); tool = os.path.join(fetch('github-fake-contrib'), 'generate.sh')
    bash_seeded(d, 703, tool, args='400', env={'TZ': 'America/Los_Angeles'})
    set_identity(d)
    emit('E01', d, kind='constructed-faker-tool', source=None, tool='github-fake-contrib', shift_days=400, dates_faked='author-only', seed=703,
         method='esjeon/github-fake-contrib generate.sh 400 (RANDOM seeded): 1-4 commits per day for the last 400 days, git commit --date (author only)')

@case
def J01():
    rng = random.Random(704); d = new_repo(R('J01')); t = fetch('hack-github-contribution-graph')
    shutil.copy(os.path.join(t, 'hack-github-contribution.sh'), d)
    # the script exits at the first failed push, so give it a LOCAL bare repo as origin (nothing leaves the sandbox)
    bare = os.path.join(WORK, 'cases', 'J01-origin.git'); shutil.rmtree(bare, ignore_errors=True); run(['git', 'init', '-q', '--bare', bare])
    git(d, 'remote', 'add', 'origin', bare); git(d, 'config', 'push.autoSetupRemote', 'true')
    start = dt.date(2024, 1, 1); days = [start + dt.timedelta(days=i) for i in range(366)]
    picked = sorted(x for x in days if x.weekday() < 5 and rng.random() < 0.55)
    open(os.path.join(d, 'date.txt'), 'w').write('\n'.join(x.isoformat() for x in picked) + '\n')
    run(['bash', 'hack-github-contribution.sh'], cwd=d, check=False, env={'TZ': 'Asia/Ho_Chi_Minh'})
    emit('J01', d, kind='constructed-faker-tool', source=None, tool='hack-github-contribution-graph', shift_days=None, dates_faked='author-only', seed=704,
         method='jameskaois/hack-github-contribution-graph script with a seeded date.txt (55%% of 2024 weekdays, %d dates): one commit per date at 12:00 local, git commit --date (author only); each push goes to a local bare repo inside the sandbox' % len(picked))

def committee(cid, seed, y0, y1, density):
    rng = random.Random(seed); t = fetch('git-committee'); d = os.path.join(WORK, 'cases', cid + 'w')
    if os.path.exists(d): shutil.rmtree(d)
    shutil.copytree(t, d, ignore=shutil.ignore_patterns('.git'))
    contrib = []; x = dt.date(y0, 1, 1)
    while x <= dt.date(y1, 12, 31):
        w = 1.0 if x.weekday() < 5 else 0.25
        contrib.append({'date': x.isoformat(), 'count': rng.choice([1, 1, 2, 3, 4, 6]) if rng.random() < density * w else 0}); x += dt.timedelta(days=1)
    json.dump({'contributions': contrib[::-1]}, open(os.path.join(d, 'data.json'), 'w'))
    run(['bash', 'committee.sh', '-f', 'data.json'], cwd=d, env={'TZ': 'Asia/Jerusalem'})
    repo = glob.glob(os.path.join(d, 'repos', '*-commits'))[0]
    set_identity(repo); git(repo, 'branch', '-M', 'main', check=False)
    return repo

@case
def R01():
    repo = committee('R01', 705, 2021, 2022, 0.6)
    emit('R01', repo, kind='constructed-faker-tool', source=None, tool='git-committee', shift_days=None, dates_faked='author-only', seed=705,
         method='TomerRon/git-committee -f data.json (seeded contribution calendar 2021-2022, 60%% of weekdays): "commit" commits at 12:00; the tool exports GIT_COMMITER_DATE (sic) so only author dates are faked')

@case
def R02():
    repo = committee('R02', 706, 2023, 2024, 0.35)
    src = fetch('ufo'); run('git -C %s archive HEAD | tar -x -C %s' % (src, repo)); git(repo, 'add', '-A'); git(repo, 'commit', '-q', '-m', 'Add project')
    emit('R02', repo, kind='constructed-faker-tool', source='ufo', tool='git-committee', shift_days=None, dates_faked='author-only', seed=706,
         method='git-committee calendar for 2023-2024 (35%% of weekdays), then the real project files added today in one "Add project" commit (honest date)')

def fakehub_bin():
    b = os.path.join(WORK, 'fakehub-bin', 'fakehub')
    if os.path.exists(b): return b
    rel = json.loads(run(['curl', '-sL', 'https://api.github.com/repos/lordofwizard/fakehub/releases/latest']))
    asset = [a for a in rel.get('assets', []) if 'linux' in a['name'].lower() and a['name'].endswith('.tar.gz')]
    if not asset: raise RuntimeError('no linux release asset: %s' % [a['name'] for a in rel.get('assets', [])])
    os.makedirs(os.path.dirname(b), exist_ok=True)
    run('curl -sL %s | tar -xz -C %s' % (asset[0]['browser_download_url'], os.path.dirname(b)))
    found = [p for p in glob.glob(os.path.join(os.path.dirname(b), '**', 'fakehub'), recursive=True) if os.path.isfile(p)]
    if os.path.abspath(found[0]) != b: shutil.copy(found[0], b)
    os.chmod(b, 0o755)
    USED['fakehub-release'] = {'url': asset[0]['browser_download_url'], 'tag': rel.get('tag_name')}
    return b

@case
def F01():
    fetch('fakehub'); b = fakehub_bin(); d = os.path.join(WORK, 'cases', 'F01')
    if os.path.exists(d): shutil.rmtree(d)
    run([b, '--dir', d, '--start', '01-01-2024', '--end', '31-12-2024', '--range-start', '1', '--range-end', '4'], env={'TZ': 'Asia/Kolkata'}, input=b'y\n')
    set_identity(d); git(d, 'branch', '-M', 'main', check=False)
    emit('F01', d, kind='constructed-faker-tool', source=None, tool='fakehub', shift_days=None, dates_faked='see stats', seed=None,
         method='lordofwizard/fakehub (release binary, libgit2) --start 01-01-2024 --end 31-12-2024 --range-start 1 --range-end 4')

@case
def F02():
    fetch('fakehub'); b = fakehub_bin(); d = os.path.join(WORK, 'cases', 'F02')
    if os.path.exists(d): shutil.rmtree(d)
    run([b, '--dir', d, '--back', '90', '--fixed-number', '2'], env={'TZ': 'UTC'}, input=b'y\n')
    set_identity(d); git(d, 'branch', '-M', 'main', check=False)
    emit('F02', d, kind='constructed-faker-tool', source=None, tool='fakehub', shift_days=90, dates_faked='see stats', seed=None,
         method='lordofwizard/fakehub --back 90 --fixed-number 2 (two commits a day for the last 90 days)')

if __name__ == '__main__':
    git(WORK, 'config', '--global', 'user.name', PERSONA[0], check=False)
    git(WORK, 'config', '--global', 'user.email', PERSONA[1], check=False)
    git(WORK, 'config', '--global', 'init.defaultBranch', 'main', check=False)
    git(WORK, 'config', '--global', 'advice.detachedHead', 'false', check=False)
    want = sys.argv[1:] or list(CASES)
    errors = {}
    for cid in want:
        t0 = time.time()
        try:
            CASES[cid]()
        except Exception as e:
            errors[cid] = str(e)[-2500:]; print('FAIL', cid, str(e)[-800:], flush=True)
        print('  %s took %.0fs' % (cid, time.time() - t0), flush=True)
    mf = os.path.join(OUT, 'manifest2.json')
    old = json.load(open(mf)) if os.path.exists(mf) else {'cases': [], 'sources_used': {}}
    keep = [c for c in old['cases'] if c['id'] not in {m['id'] for m in MANIFEST}]
    srcs = dict(old.get('sources_used', {})); srcs.update(USED)
    json.dump({'cases': keep + MANIFEST, 'sources_used': srcs, 'errors': errors, 'build_start_last_run': BUILD_START}, open(mf, 'w'), indent=1)
    print('built', len(MANIFEST), 'failed', len(errors))
