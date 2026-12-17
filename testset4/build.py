#!/usr/bin/env python3
"""Test set 4 ("realistic portfolios") for the backdated-history detector evaluation.

30 real public portfolio-style repositories (created on GitHub 2024-2026, MIT licensed, each with a
lock file) give 60 cases with labels by construction:

  H4-NN  honest      kind=real-portfolio    the repository as it is, full history up to the pinned SHA
  B4-NN  backdated   kind=backdated-replay  the same project re-dated so it looks 3-5 years older

Backdated construction (per case, fixed seed derived from the case id):
  * method "replay": every first-parent commit of the real project, in order, re-committed with the
    real commit's exact tree (files, lock files included, are byte-identical at each step), the
    real author identity and message (AI-assistant trailers removed, as a forger would), and new
    author AND committer dates on the new timeline.
  * method "split": the real project's final tree split into 25-60 commits (manifest and lock file
    always land together), ordered like a project is built up (setup, source, tests, docs, CI), with
    ordinary commit messages, identity of the project's main author. Each file is byte-identical to
    the real final file; the last commit's tree equals the real HEAD tree.
  * timeline: starts shift_days (3-5 years, seeded) before the real first commit and ends a few
    days before the real HEAD date; sessions separated by heavy-tailed gaps, ~85-90% on weekdays,
    working hours (some evenings) in the author's own UTC offset, 1-5 commits per session minutes
    apart. GIT_AUTHOR_DATE == GIT_COMMITTER_DATE except ~8% where the committer is seconds to
    minutes later (amend/rebase), so git log looks ordinary.

Only plumbing is used (fetch, cat-file, ls-tree, update-index, write-tree, commit-tree, bundle);
nothing is checked out. Commit SHAs are deterministic for a given pinned input; bundle file bytes
may differ between git versions, so compare refs (git bundle list-heads), not bundle checksums.

Usage:
  python3 build.py --plan                   # write cases.jsonl only (no network, no git)
  nice -n 10 python3 build.py               # build all 60 bundles (default --jobs 6)
  python3 build.py --only H4-21,B4-21 --out /tmp/x      # a subset into another folder
  python3 build.py --only B4-21 --method split --out /tmp/y   # force a method (testing)
Outputs (in --out, default: this script's folder): bundles/<id>.bundle, cases.jsonl,
build_report.jsonl (per case: commit count, first/last dates, final tree check, bundle head).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PINNED_AT = "2026-12-17"

# (n, repo_url, pinned HEAD sha, default branch, language, project type, licence (GitHub SPDX), backdating method)
CASES = [
    ( 1, "https://github.com/laubonghaudoi/subtitle-editor", "65b0f194fc861f91e023c6860ba5f6288b071a66", "main", "TypeScript", "web app", "MIT", "replay"),
    ( 2, "https://github.com/AtotheY/Linktree-nextjs-supabase-template", "83eea72da38debc5e4703ad03585b56ea4a64403", "main", "TypeScript", "web app", "MIT", "split"),
    ( 3, "https://github.com/Sahil-Sharma-23/supa-next-shad-auth", "c387f3dada6e8b1e31e10f6060a0953844aa0255", "main", "TypeScript", "web app", "MIT", "replay"),
    ( 4, "https://github.com/AlbertHernandez/nestjs-hexagonal-architecture-example", "dbb23feceb117c22f3ea04caee5bc20884203ae8", "main", "TypeScript", "API", "MIT", "split"),
    ( 5, "https://github.com/halitsever/nest-cloudflare-turnstile", "2aca13f937f9a2de83459f47e32c0da391053e43", "main", "TypeScript", "API middleware", "MIT", "replay"),
    ( 6, "https://github.com/tinyfroggy/twlint", "33e05466bdbe818070f9d85bda83cd8c62638c90", "main", "TypeScript", "CLI", "MIT", "split"),
    ( 7, "https://github.com/baktakt/plcr-studio", "32625203b84c5107644e5718f600d762ebbe1349", "main", "TypeScript", "web app", "MIT", "replay"),
    ( 8, "https://github.com/ftaricano/mcp-onedrive-sharepoint", "be9f30b682ab11610cbeff8f0460c7021c78e9a0", "main", "TypeScript", "CLI + MCP server", "MIT", "split"),
    ( 9, "https://github.com/marksantiago290/Real-time-Forex-MERN", "4561ae6bf1944f07449a9e656b7061b5111885d4", "master", "JavaScript", "web app", "MIT", "replay"),
    (10, "https://github.com/seedy60/fuse", "7a0a889de0143799881aaa21830c8d8db33fc4a5", "main", "JavaScript", "web app", "MIT", "split"),
    (11, "https://github.com/yafira/fluoro", "ff1b3aed342ba455350dbebb05828232a8d881fc", "main", "JavaScript", "web app", "MIT", "replay"),
    (12, "https://github.com/ahmedabbas52233-a11y/Secure-Cave", "3e9381264f1d8930ca148d9b21f70cfe96262e21", "main", "JavaScript", "web app", "MIT", "split"),
    (13, "https://github.com/CGG888/channel-sentinel", "f9d6f769e579def36508a35d50a8a46f53e7a101", "main", "JavaScript", "web app", "MIT", "replay"),
    (14, "https://github.com/Stijnus/dsh-moodboard", "4c86eb8afc9981963a0900a663e906cd29719092", "main", "JavaScript", "web app", "MIT", "split"),
    (15, "https://github.com/TiagoMauricio/pexa", "b1f6b97e2956978726627734cb804018c749c5e0", "main", "Python", "API", "MIT", "replay"),
    (16, "https://github.com/vorniches/tapnote", "791148aeb371c6c2e88a6da2b1e8e4c558c8fc1e", "master", "Python", "web app", "MIT", "split"),
    (17, "https://github.com/Reginleif86/proxtagger", "72c7294113782a7cf5bcf7013ff76d85ae0cc1d8", "main", "Python", "web app", "MIT", "replay"),
    (18, "https://github.com/avibn/telegram-downloader", "a4542e1f64be4ca207e3aa34f603d9e5fc9211d9", "main", "Python", "bot", "MIT", "split"),
    (19, "https://github.com/nachoal/ai-fleet", "59389c25b3b631b4b07c9914291a2141294f6412", "main", "Python", "CLI", "MIT", "replay"),
    (20, "https://github.com/jman4162/slopscore", "ef9911f17863b12409f29449cacc786a41392cff", "main", "Python", "CLI", "MIT", "split"),
    (21, "https://github.com/idsulik/swama", "516b1875c25518d9a33c95fe299e13cd5a2c38d6", "main", "Go", "CLI", "MIT", "replay"),
    (22, "https://github.com/worlpaker/gitty", "7a5d1e313596708e03adce5634ae12858eb5755d", "main", "Go", "CLI", "MIT", "split"),
    (23, "https://github.com/yuucu/todotui", "7aa9d6365fd62017066d7e9e29dff97d2309489d", "main", "Go", "TUI", "MIT", "replay"),
    (24, "https://github.com/Maksim-Gr/kkon", "f47419faaa106ff9f166a526d89ff2b3dd07e05c", "main", "Go", "CLI", "MIT", "split"),
    (25, "https://github.com/gkoos/eris", "3feef4e16748eacbf4152cc7ceb49faf38a8d5ea", "main", "Go", "CLI", "MIT", "replay"),
    (26, "https://github.com/sfeSantos/mockiapi", "c205d1e46819ec01f81afa7dc6a296fbc39e8648", "main", "Rust", "web server", "MIT", "split"),
    (27, "https://github.com/SamuelSchlesinger/tshts", "b511e45bbd82d561a05d4997e0ea77a1acf28a77", "main", "Rust", "TUI", "MIT", "replay"),
    (28, "https://github.com/vladkens/badges", "94c15b0d4e3bf1c4522ebeeef68f3301db3cd1ea", "main", "Rust", "web service", "MIT", "split"),
    (29, "https://github.com/lucascampos42/DevStation", "200e382f67de97484f65418884e5ec0e3c6d17f4", "main", "Rust", "desktop app", "MIT", "replay"),
    (30, "https://github.com/byAbas/archgram", "1308dff84dfac1537a60391c6485b79016d32c9a", "main", "Rust", "CLI", "MIT", "split"),
]

GIT_ENV = {
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
    "LC_ALL": "C",
    "TZ": "UTC",
}

AI_TRAILER = re.compile(
    rb"^\s*(co-authored-by:.*(claude|anthropic|copilot|openai|chatgpt|codex|cursor|devin|gemini|aider)"
    rb"|.*generated with \[?claude code|.*\xf0\x9f\xa4\x96 generated with).*$",
    re.I,
)


def case_seed(case_id):
    return int(hashlib.sha256(("testset4:" + case_id).encode()).hexdigest()[:12], 16)


def plan_shift(case_id):
    """First draw of the case's RNG: the shift in days (3-5 years). Plan mode needs only this."""
    rng = random.Random(case_seed(case_id))
    return rng, rng.randint(3 * 365, 5 * 365)


def git(repo, *args, inp=None, env=None, check=True):
    e = dict(os.environ)
    e.update(GIT_ENV)
    if env:
        e.update(env)
    p = subprocess.run(["git", "-C", repo, *args], input=inp, capture_output=True, env=e)
    if check and p.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args[:3]), p.stderr.decode(errors="replace")[-800:]))
    return p.stdout


def plan_rows(out_rel="bundles"):
    rows = []
    for n, url, sha, branch, lang, ptype, lic, method in CASES:
        hid, bid = "H4-%02d" % n, "B4-%02d" % n
        rows.append({
            "id": hid, "label": "honest", "kind": "real-portfolio", "repo_url": url, "sha": sha,
            "bundle": "%s/%s.bundle" % (out_rel, hid),
            "method": "unchanged public repository (%s %s), full history up to the pinned HEAD SHA (pinned %s)" % (lang, ptype, PINNED_AT),
            "shift_days": None, "licence": "%s (LICENSE in repository)" % lic,
        })
        _, shift = plan_shift(bid)
        if method == "replay":
            m = ("replay: every first-parent commit of the real project re-committed with its exact tree, author and message, "
                 "author+committer dates moved to a new weekday/working-hours timeline starting shift_days before the real first commit; seed %d" % case_seed(bid))
        else:
            m = ("split: the real final tree (files byte-identical, lock file with its manifest) split into 25-60 commits with ordinary messages, "
                 "author+committer dates on a new weekday/working-hours timeline starting shift_days before the real first commit; seed %d" % case_seed(bid))
        rows.append({
            "id": bid, "label": "backdated", "kind": "backdated-replay", "repo_url": url, "sha": sha,
            "bundle": "%s/%s.bundle" % (out_rel, bid), "method": m, "shift_days": shift,
            "licence": "%s (LICENSE in repository; derived copy for evaluation only)" % lic,
        })
    return rows


# ---------------------------------------------------------------- raw commit parsing

def parse_commit(raw):
    head, _, msg = raw.partition(b"\n\n")
    hdr = {"parent": []}
    last = None
    for line in head.split(b"\n"):
        if line.startswith(b" ") and last:   # continuation (gpgsig, mergetag)
            continue
        k, _, v = line.partition(b" ")
        last = k
        if k == b"parent":
            hdr["parent"].append(v.decode())
        elif k in (b"tree", b"author", b"committer", b"encoding"):
            hdr[k.decode()] = v
    m = re.match(rb"^(.*) <(.*)> (-?\d+) ([+-]\d{4})$", hdr["author"])
    hdr["a_name"], hdr["a_email"], hdr["a_time"], hdr["a_tz"] = m.group(1), m.group(2), int(m.group(3)), m.group(4).decode()
    hdr["tree"] = hdr["tree"].decode()
    hdr["msg"] = msg
    return hdr


def read_commits(repo, shas):
    """cat-file --batch for many commits at once."""
    out = git(repo, "cat-file", "--batch", inp=("\n".join(shas) + "\n").encode())
    res, i = [], 0
    for _ in shas:
        nl = out.index(b"\n", i)
        sha, typ, size = out[i:nl].split(b" ")
        size = int(size)
        res.append(parse_commit(out[nl + 1: nl + 1 + size]))
        i = nl + 1 + size + 1
    return res


def tz_minutes(tz):
    sign = -1 if tz[0] == "-" else 1
    return sign * (int(tz[1:3]) * 60 + int(tz[3:5]))


def clean_message(msg):
    lines = [l for l in msg.split(b"\n") if not AI_TRAILER.match(l)]
    text = b"\n".join(lines).rstrip() + b"\n"
    return text if text.strip() else b"Update files\n"


# ---------------------------------------------------------------- timeline

def make_timeline(rng, n, start_local, end_local, tz_min):
    """n strictly increasing (author_epoch, committer_epoch) pairs between start and end (local naive datetimes)."""
    sizes = []
    while sum(sizes) < n:
        sizes.append(min(1 + int(rng.expovariate(1 / 1.4)), 5))
    sizes[-1] -= sum(sizes) - n
    if sizes[-1] <= 0:
        sizes.pop()
    s = len(sizes)
    gaps = [rng.lognormvariate(0, 1.15) for _ in range(s - 1)]
    total = sum(gaps) or 1.0
    span_days = max((end_local.date() - start_local.date()).days, s)
    days, cum = [start_local.date()], 0.0
    for g in gaps:
        cum += g
        days.append(start_local.date() + dt.timedelta(days=int(round(span_days * cum / total))))
    fixed = []
    for d in days:
        if d.weekday() >= 5 and rng.random() < 0.88:   # most weekend sessions move to a weekday
            d = d + dt.timedelta(days=7 - d.weekday()) if rng.random() < 0.5 else d - dt.timedelta(days=d.weekday() - 4)
        d = max(min(d, end_local.date()), start_local.date())
        fixed.append(d)
    fixed.sort()
    out, prev = [], None
    for d, k in zip(fixed, sizes):
        mins = [rng.randint(6, 95) for _ in range(k - 1)]
        dur = sum(mins)
        if d.weekday() >= 5:
            h = rng.randint(10, 16)
        elif rng.random() < 0.18:
            h = rng.randint(19, 21)
        else:
            h = rng.choice([9, 9, 10, 10, 11, 11, 13, 14, 14, 15, 15, 16, 17])
        t = dt.datetime.combine(d, dt.time(h, rng.randint(0, 59), rng.randint(0, 59)))
        latest = dt.datetime.combine(d, dt.time(23, 15)) - dt.timedelta(minutes=dur)
        t = min(t, latest)
        if prev is not None and t <= prev:
            t = prev + dt.timedelta(minutes=rng.randint(20, 90))
        for j in range(k):
            if j:
                t = t + dt.timedelta(minutes=mins[j - 1], seconds=rng.randint(0, 59))
            out.append(t)
            prev = t
    res = []
    for t in out:
        a = int((t - dt.timedelta(minutes=tz_min)).replace(tzinfo=dt.timezone.utc).timestamp())
        c = a + (rng.randint(4, 300) if rng.random() < 0.08 else 0)
        res.append((a, c))
    for i in range(1, len(res)):   # strict monotonic safety
        if res[i][0] <= res[i - 1][1]:
            d0 = res[i - 1][1] + 61 - res[i][0]
            res[i] = (res[i][0] + d0, res[i][1] + d0)
    return res


def fmt_date(epoch, tz):
    return "@%d %s" % (epoch, tz)


# ---------------------------------------------------------------- split planning

LOCKS = {"package-lock.json": "package.json", "yarn.lock": "package.json", "pnpm-lock.yaml": "package.json",
         "poetry.lock": "pyproject.toml", "uv.lock": "pyproject.toml", "Cargo.lock": "Cargo.toml", "go.sum": "go.mod"}
SETUP = {"package.json", "pyproject.toml", "Cargo.toml", "go.mod", "requirements.txt", ".gitignore", "LICENSE",
         "LICENSE.md", "README.md", "README", "tsconfig.json", "setup.py", "setup.cfg", "Makefile", ".editorconfig",
         ".nvmrc", ".python-version", "rust-toolchain.toml", "vite.config.ts", "vite.config.js", "next.config.js",
         "next.config.mjs", "next.config.ts", "tailwind.config.js", "tailwind.config.ts", "postcss.config.js",
         "postcss.config.mjs", ".env.example", "Dockerfile", "docker-compose.yml", ".eslintrc.json", ".prettierrc",
         "eslint.config.js", "eslint.config.mjs"}
CORE_DIRS = ("src", "lib", "app", "internal", "pkg", "cmd", "server", "api", "core", "backend", "frontend", "client")


def file_rank(path):
    base = path.rsplit("/", 1)[-1]
    top = path.split("/", 1)[0] if "/" in path else ""
    low = path.lower()
    if "/" not in path and (base in SETUP or base in LOCKS or base.startswith("requirements")):
        return 0
    if re.search(r"(^|/)(tests?|__tests__|spec|e2e)(/|$)|_test\.go$|\.test\.|\.spec\.|^test_|/test_", low):
        return 3
    if top in (".github", ".gitlab", ".circleci") or low.startswith("docs/") or base.lower().endswith((".md", ".rst")):
        return 4
    if re.search(r"\.(png|jpe?g|gif|svg|ico|webp|mp4|mp3|wav|woff2?|ttf|otf|pdf)$", low):
        return 2.5
    if top in CORE_DIRS or "/" not in path:
        return 1
    return 2


def plan_split(rng, files, n_target):
    """files: list of (mode, type, sha, path). Returns list of chunks (lists of entries)."""
    by_path = {f[3]: f for f in files}
    units, used = [], set()
    for f in sorted(files, key=lambda f: (file_rank(f[3]), os.path.dirname(f[3]), f[3])):
        p = f[3]
        if p in used:
            continue
        unit = [f]
        used.add(p)
        d, base = os.path.dirname(p), os.path.basename(p)
        partners = [os.path.join(d, l) for l, m in LOCKS.items() if m == base] if base in LOCKS.values() else []
        if base in LOCKS:
            partners.append(os.path.join(d, LOCKS[base]))
        for q in partners:
            if q in by_path and q not in used:
                unit.append(by_path[q])
                used.add(q)
        units.append(unit)
    n = max(1, min(n_target, len(units)))
    # first chunk: a small setup commit; remaining boundaries random, biased to directory changes
    w = [rng.random() + 0.25 for _ in range(len(units))]
    cuts = set()
    cand = list(range(1, len(units)))
    dirs = [os.path.dirname(u[0][3]) for u in units]
    weights = [w[i] * (3.0 if dirs[i] != dirs[i - 1] else 1.0) for i in cand]
    while len(cuts) < n - 1 and cand:
        i = rng.choices(range(len(cand)), weights=weights)[0]
        cuts.add(cand.pop(i))
        weights.pop(i)
    chunks, cur = [], []
    for i, u in enumerate(units):
        if i in cuts and cur:
            chunks.append(cur)
            cur = []
        cur.extend(u)
    if cur:
        chunks.append(cur)
    return chunks


def split_message(rng, idx, chunk, seen_dirs):
    paths = [c[3] for c in chunk]
    if idx == 0:
        return rng.choice(["Initial commit", "Initial commit", "Initial project setup", "first commit", "Set up project"])
    bases = {os.path.basename(p) for p in paths}
    if bases & set(LOCKS):
        return rng.choice(["Add dependencies", "Set up dependencies", "Add package config and lock file", "Update dependencies"])
    ranks = Counter(file_rank(p) for p in paths)
    top = ranks.most_common(1)[0][0]
    dirs = Counter(os.path.dirname(p) or "." for p in paths)
    d = dirs.most_common(1)[0][0]
    name = os.path.basename(d) if d != "." else os.path.splitext(os.path.basename(paths[0]))[0]
    if len(paths) == 1:
        name = os.path.splitext(os.path.basename(paths[0]))[0]
    first_time = d not in seen_dirs
    seen_dirs.add(d)
    if top == 4:
        if any(p.startswith(".github/") for p in paths):
            return rng.choice(["Add CI workflow", "Set up GitHub Actions", "CI: add workflow"])
        return rng.choice(["Update README", "Add documentation", "Docs: add usage notes", "Write docs for %s" % name])
    if top == 3:
        return rng.choice(["Add tests for %s" % name, "Add %s tests" % name, "Tests: cover %s" % name, "More tests"])
    if top == 2.5:
        return rng.choice(["Add assets", "Add images", "Add static assets", "Add icons"])
    if top == 0:
        return rng.choice(["Add config", "Update project config", "Add tooling config", "Configure build"])
    if first_time:
        return rng.choice(["Add %s" % name, "Add %s module" % name, "Implement %s" % name, "%s: initial implementation" % name, "Start %s" % name])
    parent = os.path.basename(d) if d != "." else "project"
    return rng.choice(["Add %s" % name, "Add %s to %s" % (name, parent), "%s: add %s" % (parent, name), "Implement %s" % name,
                       "Continue %s" % parent, "WIP %s" % parent, "Add %s (wip)" % name])


# ---------------------------------------------------------------- build one project

def fetch(work, url, sha, branch):
    src = os.path.join(work, "src.git")
    if not os.path.isdir(src):
        os.makedirs(src)
        git(src, "init", "-q", "--bare")
    have = subprocess.run(["git", "-C", src, "cat-file", "-e", sha + "^{commit}"], capture_output=True).returncode == 0
    if not have:
        p = subprocess.run(["git", "-C", src, "fetch", "-q", "--no-tags", url, sha], capture_output=True,
                           env={**os.environ, **GIT_ENV})
        if p.returncode != 0:   # fall back to the branch, then require the sha
            git(src, "fetch", "-q", "--no-tags", url, "+refs/heads/%s:refs/remotes/o/%s" % (branch, branch))
    git(src, "update-ref", "refs/heads/" + branch, sha)
    git(src, "symbolic-ref", "HEAD", "refs/heads/" + branch)
    return src


def build_backdated(src, work, case_id, sha, branch, method, out_bundle):
    rng, shift = plan_shift(case_id)
    fp = git(src, "rev-list", "--first-parent", "--reverse", sha).decode().split()
    commits = read_commits(src, fp)
    first, last = commits[0], commits[-1]
    authors = Counter((c["a_name"], c["a_email"]) for c in commits)
    main_author = authors.most_common(1)[0][0]
    tzc = Counter(c["a_tz"] for c in commits if (c["a_name"], c["a_email"]) == main_author)
    tz = tzc.most_common(1)[0][0]
    tzm = tz_minutes(tz)
    first_local = dt.datetime.fromtimestamp(first["a_time"], dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(minutes=tz_minutes(first["a_tz"]))
    head_local = dt.datetime.fromtimestamp(last["a_time"], dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(minutes=tz_minutes(last["a_tz"]))
    start_local = first_local - dt.timedelta(days=shift)
    end_local = head_local - dt.timedelta(days=rng.randint(1, 6))
    final_tree = last["tree"]

    dst = os.path.join(work, "bd.git")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    git(dst, "init", "-q", "--bare")
    with open(os.path.join(dst, "objects", "info", "alternates"), "w") as fh:
        fh.write(os.path.join(os.path.abspath(src), "objects") + "\n")

    steps = []   # (tree, name, email, message)
    if method == "replay":
        for c in commits:
            steps.append((c["tree"], c["a_name"], c["a_email"], clean_message(c["msg"])))
    else:
        files = []
        for line in git(src, "ls-tree", "-r", "-z", "--full-tree", sha).split(b"\0"):
            if not line:
                continue
            meta, path = line.split(b"\t", 1)
            mode, typ, osha = meta.decode().split()
            files.append((mode, typ, osha, path.decode("utf-8", "surrogateescape")))
        chunks = plan_split(rng, files, rng.randint(25, 60))
        idx_file = os.path.join(work, "split.index")
        if os.path.exists(idx_file):
            os.remove(idx_file)
        env = {"GIT_INDEX_FILE": idx_file}
        seen = set()
        for i, ch in enumerate(chunks):
            info = "".join("%s %s\t%s\0" % (m, o, p) for m, t, o, p in ch).encode("utf-8", "surrogateescape")
            git(dst, "update-index", "-z", "--index-info", inp=info, env=env)
            tree = git(dst, "write-tree", env=env).decode().strip()
            steps.append((tree, main_author[0], main_author[1], (split_message(rng, i, ch, seen) + "\n").encode()))
    times = make_timeline(rng, len(steps), start_local, end_local, tzm)
    parent = None
    for (tree, name, email, msg), (a, c) in zip(steps, times):
        env = {"GIT_AUTHOR_NAME": name.decode("utf-8", "replace"), "GIT_AUTHOR_EMAIL": email.decode("utf-8", "replace"),
               "GIT_AUTHOR_DATE": fmt_date(a, tz), "GIT_COMMITTER_NAME": name.decode("utf-8", "replace"),
               "GIT_COMMITTER_EMAIL": email.decode("utf-8", "replace"), "GIT_COMMITTER_DATE": fmt_date(c, tz)}
        args = ["commit-tree", "--no-gpg-sign", tree] + (["-p", parent] if parent else [])
        parent = git(dst, *args, inp=msg, env=env).decode().strip()
    git(dst, "update-ref", "refs/heads/" + branch, parent)
    git(dst, "symbolic-ref", "HEAD", "refs/heads/" + branch)
    got_tree = git(dst, "rev-parse", parent + "^{tree}").decode().strip()
    assert got_tree == final_tree, "final tree mismatch for %s" % case_id
    git(dst, "bundle", "create", "-q", os.path.abspath(out_bundle), "HEAD", "refs/heads/" + branch)
    iso = lambda e: dt.datetime.fromtimestamp(e, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": case_id, "method": method, "shift_days": shift, "commits": len(steps), "head": parent,
            "final_tree": got_tree, "final_tree_matches_real": True, "real_first_author_date": iso(first["a_time"]),
            "real_head_author_date": iso(last["a_time"]), "new_first_date": iso(times[0][0]),
            "new_last_date": iso(times[-1][1]), "tz": tz, "real_first_parent_commits": len(commits),
            "weekday_share": round(sum(1 for a, _ in times if dt.datetime.fromtimestamp(a + tzm * 60, dt.timezone.utc).weekday() < 5) / len(times), 3),
            "committer_ne_author": sum(1 for a, c in times if a != c)}


def build_project(row, out, method_override=None, keep_work=False):
    n, url, sha, branch, lang, ptype, lic, method = row
    hid, bid = "H4-%02d" % n, "B4-%02d" % n
    method = method_override or method
    bdir = os.path.join(out, "bundles")
    os.makedirs(bdir, exist_ok=True)
    work = tempfile.mkdtemp(prefix="ts4-%02d-" % n, dir=os.path.join(out, "work"))
    reports = []
    try:
        src = fetch(work, url, sha, branch)
        hb = os.path.join(bdir, hid + ".bundle")
        git(src, "bundle", "create", "-q", os.path.abspath(hb), "HEAD", "refs/heads/" + branch)
        cnt = int(git(src, "rev-list", "--count", sha).decode())
        reports.append({"id": hid, "head": sha, "commits": cnt, "bundle_bytes": os.path.getsize(hb)})
        bb = os.path.join(bdir, bid + ".bundle")
        r = build_backdated(src, work, bid, sha, branch, method, bb)
        r["bundle_bytes"] = os.path.getsize(bb)
        reports.append(r)
    finally:
        if not keep_work:
            shutil.rmtree(work, ignore_errors=True)
    return reports


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=HERE)
    ap.add_argument("--plan", action="store_true", help="write cases.jsonl only")
    ap.add_argument("--only", default="", help="comma-separated case ids (H4-NN/B4-NN; either builds the pair)")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--method", choices=["replay", "split"], help="override the method (testing only)")
    ap.add_argument("--keep-work", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "cases.jsonl"), "w") as fh:
        for r in plan_rows():
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.plan:
        print("wrote", os.path.join(a.out, "cases.jsonl"))
        return
    want = {int(x.split("-")[1]) for x in a.only.split(",") if x.strip()}
    todo = [c for c in CASES if not want or c[0] in want]
    os.makedirs(os.path.join(a.out, "work"), exist_ok=True)
    reports, failed = [], []
    with cf.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        futs = {ex.submit(build_project, c, a.out, a.method, a.keep_work): c for c in todo}
        for f in cf.as_completed(futs):
            c = futs[f]
            try:
                rs = f.result()
                reports.extend(rs)
                print("ok   %02d %s -> %s" % (c[0], c[1], ", ".join("%s:%d commits" % (r["id"], r["commits"]) for r in rs)), flush=True)
            except Exception as e:  # keep going; report at the end
                failed.append((c[0], c[1], str(e)))
                print("FAIL %02d %s: %s" % (c[0], c[1], e), flush=True)
    reports.sort(key=lambda r: (int(r["id"][3:]), r["id"][0] != "H"))
    with open(os.path.join(a.out, "build_report.jsonl"), "w") as fh:
        for r in reports:
            fh.write(json.dumps(r) + "\n")
    if not a.keep_work:
        shutil.rmtree(os.path.join(a.out, "work"), ignore_errors=True)
    print("%d bundles written, %d projects failed" % (len(reports), len(failed)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
