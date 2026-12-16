#!/usr/bin/env python3
"""Pin public repos: full bare clone, HEAD sha, size, date statistics, licence, README head.
Usage: python3 pin_public.py candidates.json out.json"""
import json, os, subprocess, sys, shutil, tempfile, re, concurrent.futures as cf
from datetime import datetime, timezone

def sh(args, cwd=None, timeout=600):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, errors='replace')

LIC_FILES = ['LICENSE','LICENSE.md','LICENSE.txt','LICENCE','COPYING','COPYING.txt','LICENSE-MIT','LICENSE-APACHE','license','License','license.md','License.txt','LICENSE.rst','COPYRIGHT','UNLICENSE','LICENSE.TXT']
def detect_licence(text):
    t = text.lower()
    if 'apache license' in t and 'version 2.0' in t: return 'Apache-2.0'
    if 'mit license' in t or 'permission is hereby granted, free of charge' in t: return 'MIT'
    if 'gnu general public license' in t and 'version 3' in t: return 'GPL-3.0'
    if 'gnu general public license' in t and 'version 2' in t: return 'GPL-2.0'
    if 'gnu lesser general public' in t or 'gnu library general public' in t: return 'LGPL'
    if 'mozilla public license' in t: return 'MPL-2.0'
    if 'eclipse public license' in t: return 'EPL'
    if 'this is free and unencumbered software' in t: return 'Unlicense'
    if 'redistribution and use in source and binary forms' in t:
        return 'BSD-3-Clause' if ('neither the name' in t or 'endorse or promote' in t) else 'BSD-2-Clause'
    if 'permission to use, copy, modify, and/or distribute' in t or 'permission to use, copy, modify, and distribute' in t: return 'ISC'
    if 'zlib' in t and 'altered source versions' in t: return 'Zlib'
    if 'creative commons' in t: return 'CC'
    if 'do what the fuck' in t: return 'WTFPL'
    return 'other (see file)'

def stats(d, created_at=None):
    out = {}
    r = sh(['git','log','--all' if False else 'HEAD','--format=%H%x09%at%x09%ct%x09%ae%x09%ce%x09%P%x09%s'], cwd=d)
    rows = [l.split('\t') for l in r.stdout.splitlines() if l]
    at = [int(x[1]) for x in rows]; ct = [int(x[2]) for x in rows]
    out['n_commits'] = len(rows)
    if not rows: return out
    iso = lambda s: datetime.fromtimestamp(s, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    out['first_author_date'] = iso(min(at)); out['first_committer_date'] = iso(min(ct))
    out['last_author_date'] = iso(max(at)); out['last_committer_date'] = iso(max(ct))
    out['n_author_ne_committer'] = sum(1 for a,c in zip(at,ct) if a!=c)
    out['n_committer_minus_author_gt_1d'] = sum(1 for a,c in zip(at,ct) if c-a>86400)
    out['n_committer_before_author'] = sum(1 for a,c in zip(at,ct) if c<a)
    out['n_merges'] = sum(1 for x in rows if len(x[5].split())>1)
    out['n_authors'] = len(set(x[3] for x in rows)); out['n_committers'] = len(set(x[4] for x in rows))
    out['n_roots'] = sum(1 for x in rows if not x[5].strip())
    if created_at:
        ca = int(datetime.strptime(created_at[:10], '%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp())
        out['created_at'] = created_at
        out['n_author_before_created'] = sum(1 for a in at if a < ca - 86400)
        out['n_committer_before_created'] = sum(1 for c in ct if c < ca - 86400)
        out['sample_subjects'] = sorted(set(x[6][:60] for x in rows))[:8]
    return out

def pin(c):
    url = c['url']; d = tempfile.mkdtemp(prefix='pin')
    res = dict(c)
    try:
        r = sh(['git','clone','--bare','--quiet',url+'.git', d+'/r'], timeout=900)
        if r.returncode: res['error'] = r.stderr[-300:]; return res
        g = d+'/r'
        res['sha'] = sh(['git','rev-parse','HEAD'], cwd=g).stdout.strip()
        res['default_branch'] = sh(['git','symbolic-ref','--short','HEAD'], cwd=g).stdout.strip()
        res['clone_bytes'] = int(sh(['du','-sb',g]).stdout.split()[0])
        res.update(stats(g, c.get('created_at')))
        names = sh(['git','ls-tree','--name-only','HEAD'], cwd=g).stdout.split('\n')
        lic = None
        for n in LIC_FILES:
            if n in names:
                t = sh(['git','show','HEAD:'+n], cwd=g).stdout
                lic = (n, detect_licence(t)); break
        if not lic:
            for n in names:
                if re.match(r'(?i)^(licen[sc]e|copying)', n):
                    t = sh(['git','show','HEAD:'+n], cwd=g).stdout; lic = (n, detect_licence(t)); break
        res['licence'] = '%s (%s)' % (lic[1], lic[0]) if lic else 'none found in tree'
        if c.get('kind') == 'real-faker-repo' or c.get('want_readme'):
            for n in names:
                if n.lower().startswith('readme'):
                    res['readme_head'] = sh(['git','show','HEAD:'+n], cwd=g).stdout[:1500]; break
    except Exception as e:
        res['error'] = repr(e)[:300]
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return res

if __name__ == '__main__':
    cands = json.load(open(sys.argv[1]))
    allc = cands['honest'] + cands['faker']
    with cf.ThreadPoolExecutor(8) as ex:
        out = list(ex.map(pin, allc))
    json.dump(out, open(sys.argv[2],'w'), indent=1)
    print('pinned', sum(1 for o in out if 'sha' in o), 'of', len(out))
