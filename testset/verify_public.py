#!/usr/bin/env python3
"""Check every public case (honest + real faker repo) at its pinned SHA and record history statistics.

Runs in an E2B sandbox. Treeless clone (--filter=tree:0: commits only), so even golang/go is quick.
Writes public_stats.json next to this file. Nothing is pushed anywhere.
"""
import json, os, subprocess, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = json.load(open(os.path.join(HERE, "pins.json")))
WORK = "/tmp/verify_public"
os.makedirs(WORK, exist_ok=True)
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")


def run(args, cwd=None):
    return subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True, errors="replace")


def stats(repo, sha):
    d = os.path.join(WORK, repo.replace("/", "__"))
    t0 = time.time()
    r = run(["git", "clone", "--quiet", "--bare", "--filter=tree:0", "https://github.com/%s.git" % repo, d])
    if r.returncode:
        return {"repo": repo, "sha": sha, "ok": False, "error": r.stderr[-400:]}
    if run(["git", "cat-file", "-e", sha + "^{commit}"], cwd=d).returncode:
        run(["git", "fetch", "--quiet", "--filter=tree:0", "origin", sha], cwd=d)
    if run(["git", "cat-file", "-e", sha + "^{commit}"], cwd=d).returncode:
        shutil.rmtree(d, ignore_errors=True)
        return {"repo": repo, "sha": sha, "ok": False, "error": "pinned sha not found"}
    log = run(["git", "log", "--format=%H%x09%at%x09%ct%x09%P", sha], cwd=d).stdout.splitlines()
    shutil.rmtree(d, ignore_errors=True)
    rows = []
    for line in log:
        h, at, ct, parents = (line.split("\t") + [""])[:4]
        rows.append((h, int(at), int(ct), parents.split()))
    at_of = {h: at for h, at, ct, p in rows}
    ct_of = {h: ct for h, at, ct, p in rows}
    n = len(rows)
    gaps = [ct - at for h, at, ct, p in rows]
    differ = sum(1 for g in gaps if abs(g) > 60)
    author_before_parent = sum(1 for h, at, ct, ps in rows if any(p in at_of and at < at_of[p] for p in ps))
    committer_before_parent = sum(1 for h, at, ct, ps in rows if any(p in ct_of and ct < ct_of[p] for p in ps))
    iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
    return {
        "repo": repo, "sha": sha, "ok": True, "commits": n,
        "merges": sum(1 for r_ in rows if len(r_[3]) > 1),
        "roots": sum(1 for r_ in rows if len(r_[3]) == 0),
        "earliest_author": iso(min(r_[1] for r_ in rows)),
        "earliest_committer": iso(min(r_[2] for r_ in rows)),
        "head_author": iso(rows[0][1]), "head_committer": iso(rows[0][2]),
        "author_ne_committer": differ,
        "author_ne_committer_frac": round(differ / n, 4) if n else 0,
        "max_committer_minus_author_days": round(max(gaps) / 86400, 1) if gaps else 0,
        "commits_authored_before_parent": author_before_parent,
        "commits_committed_before_parent": committer_before_parent,
        "seconds": round(time.time() - t0, 1),
    }


jobs = [(c["repo"], c["sha"]) for c in PINS["honest"] + PINS["real_faker"]]
out = {}
with ThreadPoolExecutor(6) as ex:
    for res in ex.map(lambda j: stats(*j), jobs):
        out[res["repo"]] = res
        print(json.dumps(res), flush=True)
json.dump(out, open(os.path.join(HERE, "public_stats.json"), "w"), indent=1)
bad = [k for k, v in out.items() if not v["ok"]]
print("done", len(out), "bad", bad)
sys.exit(1 if bad else 0)
