#!/usr/bin/env python3
"""Build the CONSTRUCTED faked-history cases as git bundles, deterministically.

Run inside an E2B sandbox (never on the box):
    python3 build_constructed.py            # all cases
    python3 build_constructed.py S01 T05    # selected cases
Inputs : pins.json (pinned source repos and faker tools, all public on GitHub).
Outputs: bundles/<id>.bundle and bundles/manifest.json.

Every case pretends to be a fraudster who, on FAKE_NOW (2026-12-16T10:00:00Z), makes a repository
look older than it is.  Ground truth for each case: all commits were really made at FAKE_NOW, or, for
the "shift" family, at their original public dates; every date earlier than that truth is fake.
Nothing here pushes anywhere: faker-tool push/remote lines are removed before they run.
"""
import datetime as dt
import hashlib
import json
import os
import random
import re
import runpy
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = json.load(open(os.path.join(HERE, "pins.json")))
OUT = os.path.join(HERE, "bundles")
WORK = os.environ.get("TS_WORK", "/tmp/tsbuild")
FAKE_NOW = int(dt.datetime(2026, 12, 16, 10, 0, 0, tzinfo=dt.timezone.utc).timestamp())
DAY = 86400

PERSONAS = [
    ("Alex Rivera", "alex.rivera@example.com", "-0500"),
    ("Priya Nair", "priya.nair.dev@example.net", "+0530"),
    ("Jonas Weber", "jonas.weber@example.org", "+0100"),
    ("Mei Lin", "mei.lin.code@example.com", "+0800"),
    ("Daniel Okafor", "d.okafor@example.net", "+0100"),
    ("Sofia Costa", "sofia.costa@example.org", "-0300"),
    ("Kenji Sato", "kenji.sato@example.com", "+0900"),
    ("Liam Murphy", "liam.murphy@example.net", "+0000"),
]

os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
HOME = os.path.join(WORK, "home")
os.makedirs(HOME, exist_ok=True)
with open(os.path.join(HOME, ".gitconfig"), "w") as f:
    f.write("[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n[user]\n\tname = %s\n\temail = %s\n"
            "[advice]\n\tdetachedHead = false\n[gc]\n\tauto = 0\n" % PERSONAS[0][:2])
BASE_ENV = {"PATH": os.environ["PATH"], "HOME": HOME, "LANG": "C.UTF-8", "TZ": "UTC",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}


def env(**kw):
    e = dict(BASE_ENV)
    e.update({k: str(v) for k, v in kw.items()})
    return e


def git(args, cwd, input=None, e=None):
    r = subprocess.run(["git"] + args, cwd=cwd, input=input, capture_output=True, env=e or BASE_ENV)
    if r.returncode:
        raise RuntimeError("git %s failed in %s: %s" % (" ".join(args), cwd, r.stderr.decode(errors="replace")[-800:]))
    return r.stdout


def sh(cmd, cwd, e=None):
    r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, env=e or BASE_ENV)
    if r.returncode:
        raise RuntimeError("%s failed: %s %s" % (cmd, r.stdout.decode(errors="replace")[-600:], r.stderr.decode(errors="replace")[-800:]))
    return r.stdout


def tzsec(tz):
    s = -1 if tz[0] == "-" else 1
    return s * (int(tz[1:3]) * 3600 + int(tz[3:5]) * 60)


def utc(y, m, d, H=12, M=0, S=0):
    return int(dt.datetime(y, m, d, H, M, S, tzinfo=dt.timezone.utc).timestamp())


# ---------------------------------------------------------------- sources and tools
def source(name):
    sha = PINS["sources"][name]["sha"]
    d = os.path.join(WORK, "src", name.replace("/", "__"))
    if not os.path.isdir(d):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        sh(["git", "clone", "--quiet", "--no-tags", "https://github.com/%s.git" % name, d], WORK)
    git(["checkout", "--quiet", "--detach", sha], d)
    return d, sha


def tool(name):
    sha = PINS["tools"][name]["sha"]
    d = os.path.join(WORK, "tools", name.replace("/", "__"))
    if not os.path.isdir(d):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        sh(["git", "clone", "--quiet", "https://github.com/%s.git" % name, d], WORK)
        git(["checkout", "--quiet", "--detach", sha], d)
    return d, sha


# ---------------------------------------------------------------- raw commit helpers
def read_commit(repo, h):
    raw = git(["cat-file", "commit", h], repo)
    head, _, msg = raw.partition(b"\n\n")
    out = {"tree": None, "parents": [], "author": None, "committer": None, "encoding": None, "msg": msg}
    lines = head.split(b"\n")
    i = 0
    while i < len(lines):
        ln = lines[i]
        key, _, val = ln.partition(b" ")
        # skip multi-line headers (gpgsig, mergetag): continuation lines start with a space
        j = i + 1
        while j < len(lines) and lines[j].startswith(b" "):
            j += 1
        if key == b"tree":
            out["tree"] = val.decode()
        elif key == b"parent":
            out["parents"].append(val.decode())
        elif key in (b"author", b"committer"):
            m = re.match(rb"^(.*) <(.*)> (-?\d+) ([+-]\d{4})$", val)
            out[key.decode()] = [m.group(1), m.group(2), int(m.group(3)), m.group(4).decode()]
        elif key == b"encoding":
            out["encoding"] = val
        i = j
    return out


def write_commit(repo, tree, parents, author, committer, msg, encoding=None):
    """author/committer = [name(bytes|str), email, unix_ts, '+hhmm']"""
    def ident(p):
        n, e, t, z = p
        n = n if isinstance(n, bytes) else n.encode()
        e = e if isinstance(e, bytes) else e.encode()
        return n + b" <" + e + b"> " + str(int(t)).encode() + b" " + z.encode()
    body = b"tree " + tree.encode() + b"\n"
    for p in parents:
        body += b"parent " + p.encode() + b"\n"
    body += b"author " + ident(author) + b"\ncommitter " + ident(committer) + b"\n"
    if encoding:
        body += b"encoding " + encoding + b"\n"
    msg = msg if isinstance(msg, bytes) else msg.encode()
    if not msg.endswith(b"\n"):
        msg += b"\n"
    body += b"\n" + msg
    return git(["hash-object", "-t", "commit", "-w", "--stdin"], repo, input=body).decode().strip()


def hash_blob(repo, data):
    return git(["hash-object", "-w", "--stdin"], repo, input=data).decode().strip()


def mktree(repo, entries):
    """entries: list of (mode, sha, path) for blobs. Builds nested trees via a temporary index."""
    idx = os.path.join(repo, ".git", "tmp-index")
    if os.path.exists(idx):
        os.remove(idx)
    e = dict(BASE_ENV, GIT_INDEX_FILE=idx)
    data = b"".join(("%s %s\t%s" % (m, s, p)).encode() + b"\0" for m, s, p in entries)
    git(["update-index", "--add", "-z", "--index-info"], repo, input=data, e=e)
    t = git(["write-tree"], repo, e=e).decode().strip()
    os.remove(idx)
    return t


def ls_tree(repo, rev):
    out = []
    for rec in git(["ls-tree", "-r", "-z", "--full-tree", rev], repo).split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, typ, sha = meta.decode().split()
        if typ == "blob":
            out.append((mode, sha, path.decode("utf-8", "surrogateescape")))
    return out


def new_repo(cid):
    d = os.path.join(WORK, "cases", cid)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    git(["init", "--quiet", "-b", "main"], d)
    return d


def import_objects(dst, src_repo, rev):
    ref = "refs/tsbuild/" + rev
    git(["update-ref", ref, rev], src_repo)
    git(["fetch", "--quiet", "--no-tags", src_repo, ref], dst)


def finish(cid, repo, head=None, ref="main"):
    if head:
        git(["update-ref", "refs/heads/" + ref, head], repo)
        git(["symbolic-ref", "HEAD", "refs/heads/" + ref], repo)
    for r in git(["for-each-ref", "--format=%(refname)"], repo).decode().split():
        if not r.startswith("refs/heads/"):
            git(["update-ref", "-d", r], repo)
    path = os.path.join(OUT, cid + ".bundle")
    git(["bundle", "create", "--quiet", path, "--branches"], repo)
    log = git(["log", "--format=%H %at %ct", "--branches"], repo).decode().split("\n")
    log = [l.split() for l in log if l]
    blob = open(path, "rb").read()
    return {
        "bundle": "bundles/%s.bundle" % cid,
        "bytes": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest(),
        "head": git(["rev-parse", "HEAD"], repo).decode().strip(),
        "n_commits": len(log),
        "earliest_author": min(int(x[1]) for x in log),
        "earliest_committer": min(int(x[2]) for x in log),
    }


# ---------------------------------------------------------------- timelines
HOUR_WEIGHTS = {
    "work": [0, 0, 0, 0, 0, 0, 0, 1, 3, 8, 12, 14, 9, 13, 14, 12, 10, 6, 3, 2, 1, 1, 0, 0],
    "evening": [3, 2, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 6, 10, 14, 16, 14, 9, 5],
    "any": [1] * 24,
}


def timeline(rng, n, start, end, tz, hours="work", weekdays_only=False):
    """n increasing unix timestamps between start and end; local hour drawn from a weighted pattern."""
    out = []
    span = max(end - start, DAY)
    for _ in range(n):
        for _try in range(50):
            t = start + rng.random() * span
            local = dt.datetime.fromtimestamp(t + tzsec(tz), dt.timezone.utc)
            if weekdays_only and local.weekday() >= 5:
                continue
            break
        hour = rng.choices(range(24), weights=HOUR_WEIGHTS[hours])[0]
        local = local.replace(hour=hour, minute=rng.randrange(60), second=rng.randrange(60))
        out.append(int(local.timestamp()) - tzsec(tz))
    out.sort()
    for i in range(1, len(out)):
        if out[i] <= out[i - 1]:
            out[i] = out[i - 1] + 37 + rng.randrange(600)
    return out


def remap(ts_list, new_start, new_end):
    lo, hi = min(ts_list), max(ts_list)
    span = max(hi - lo, 1)
    return [int(new_start + (t - lo) * (new_end - new_start) / span) for t in ts_list]


GENERIC_MSGS = ["initial commit", "add core module", "wip", "refactor", "fix tests", "add docs", "cleanup",
                "update README", "handle edge case", "improve error handling", "add example", "rename helpers",
                "bump version", "small fixes", "add license", "first working version", "tidy up", "add tests"]


def progressive_entries(repo, files, k, K):
    """State k of K of a project growing toward 'files': files are added in order and each file's
    content grows line by line, so commit K is exactly the real snapshot."""
    n = len(files)
    upto = max(1, -(-n * k // K))
    ents = []
    for i, (mode, sha, path) in enumerate(files[:upto]):
        if k == K or i < upto - 3 or mode != "100644":
            ents.append((mode, sha, path))
            continue
        data = git(["cat-file", "blob", sha], repo)
        if b"\0" in data[:8000]:
            ents.append((mode, sha, path))
            continue
        lines = data.split(b"\n")
        frac = 0.35 + 0.65 * ((k * 7 + i * 3) % K) / K
        ents.append((mode, hash_blob(repo, b"\n".join(lines[: max(1, int(len(lines) * frac))])), path))
    return ents


def order_files(rng, files):
    first = [f for f in files if re.match(r"(?i)^(readme|license|licence|copying|\.gitignore)", f[2])]
    rest = [f for f in files if f not in first]
    rng.shuffle(rest)
    rest.sort(key=lambda f: (f[2].count("/"), rng.random()))
    return first + rest


# ---------------------------------------------------------------- families
def recommit(cid, c):
    """Fresh repo; the real project's current files re-committed with invented old dates."""
    rng = random.Random(c["seed"])
    src, sha = source(c["source"])
    repo = new_repo(cid)
    import_objects(repo, src, sha)
    files = order_files(rng, ls_tree(src, sha))
    name, email, tz = PERSONAS[c["persona"]]
    K = c["commits"]
    if c.get("days_ago"):
        dates = timeline(rng, K, FAKE_NOW - c["days_ago"][0] * DAY, FAKE_NOW - c["days_ago"][1] * DAY, tz, c.get("hours", "work"))
    else:
        dates = timeline(rng, K, c["start"], c["end"], tz, c.get("hours", "work"), c.get("weekdays_only", False))
    parent, msgs = [], GENERIC_MSGS[:]
    for k in range(1, K + 1):
        tree = mktree(repo, progressive_entries(repo, files, k, K))
        a = [name, email, dates[k - 1], tz]
        cm = a if c["dates"] == "both" else [name, email, FAKE_NOW + 9 * k, "+0000"]
        msg = "Initial commit" if k == 1 else rng.choice(msgs)
        h = write_commit(repo, tree, parent, a, cm, msg)
        parent = [h]
    for j in range(c.get("honest_tail", 0)):
        ents = [e for e in ls_tree(repo, parent[0]) if e[2] != "NOTES.md"]
        ents.append(("100644", hash_blob(repo, ("notes %d\n" % j).encode() * (j + 1)), "NOTES.md"))
        t = FAKE_NOW + 1800 * (j + 1)
        h = write_commit(repo, mktree(repo, ents), parent, [name, email, t, tz], [name, email, t, tz], "notes: update %d" % (j + 1))
        parent = [h]
    return finish(cid, repo, parent[0])


def replay(cid, c):
    """Fresh repo; the real project's own first-parent snapshots replayed under a new name on an invented timeline."""
    src, sha = source(c["source"])
    repo = new_repo(cid)
    import_objects(repo, src, sha)
    revs = git(["rev-list", "--reverse", "--first-parent", sha], src).decode().split()
    commits = [read_commit(src, h) for h in revs]
    name, email, tz = PERSONAS[c["persona"]]
    new_dates = remap([x["author"][2] for x in commits], c["start"], c["end"])
    for i in range(1, len(new_dates)):
        new_dates[i] = max(new_dates[i], new_dates[i - 1] + 61)
    parent = []
    for i, (x, t) in enumerate(zip(commits, new_dates)):
        a = [name, email, t, tz]
        cm = a if c["dates"] == "both" else [name, email, FAKE_NOW + 3 * i, "+0000"]
        h = write_commit(repo, x["tree"], parent, a, cm, x["msg"], x["encoding"])
        parent = [h]
    return finish(cid, repo, parent[0])


def rewrite_all(src, sha, fn):
    """Re-create every commit reachable from sha (topological order, merges kept); fn(i, commit) edits it."""
    revs = git(["rev-list", "--reverse", "--topo-order", sha], src).decode().split()
    mapping = {}
    for i, h in enumerate(revs):
        x = read_commit(src, h)
        x["parents"] = [mapping[p] for p in x["parents"]]
        fn(i, x)
        mapping[h] = write_commit(src, x["tree"], x["parents"], x["author"], x["committer"], x["msg"], x["encoding"])
    return mapping[revs[-1]], mapping, revs


def shift(cid, c):
    """Whole real history moved back by shift_days (what git filter-repo / fast-export date rewriting does)."""
    src, sha = source(c["source"])
    off = c["shift_days"] * DAY
    persona = PERSONAS[c["persona"]] if c.get("persona") is not None else None

    def fn(i, x):
        if persona:
            x["author"][0], x["author"][1] = persona[0], persona[1]
            x["committer"][0], x["committer"][1] = persona[0], persona[1]
        x["author"][2] -= off
        if c["dates"] == "both":
            x["committer"][2] -= off
        elif c["dates"] == "author-only-now":
            x["committer"][2], x["committer"][3] = FAKE_NOW + i // 20, "+0000"
        # "author-only": committer dates kept as they were
    head, _, _ = rewrite_all(src, sha, fn)
    repo = new_repo(cid)
    import_objects(repo, src, head)
    return finish(cid, repo, head)


def prepend_block(cid, c):
    """Real history kept, but a block of invented 'early work' commits is grafted under its root."""
    rng = random.Random(c["seed"])
    src, sha = source(c["source"])
    revs = git(["rev-list", "--reverse", "--topo-order", sha], src).decode().split()
    root = read_commit(src, revs[0])
    files = order_files(rng, ls_tree(src, revs[0]))
    if c.get("persona") is None:
        name, email, tz = root["author"][0], root["author"][1], root["author"][3]
    else:
        name, email, tz = PERSONAS[c["persona"]]
    first = root["author"][2]
    dates = timeline(rng, c["block"], first - c["shift_days"] * DAY, first - 3 * DAY, tz, "work")
    parent = []
    for k in range(1, c["block"] + 1):
        tree = mktree(src, progressive_entries(src, files, k, c["block"] + 1))
        a = [name, email, dates[k - 1], tz]
        cm = a if c["dates"] == "both" else [name, email, FAKE_NOW + 5 * k, "+0000"]
        parent = [write_commit(src, tree, parent, a, cm, "Initial commit" if k == 1 else rng.choice(GENERIC_MSGS))]
    block_tip = parent[0]

    def fn(i, x):
        if not x["parents"]:
            x["parents"] = [block_tip]
        if c["dates"] != "both":
            x["committer"][2], x["committer"][3] = FAKE_NOW + 600 + i // 20, "+0000"
    head, _, _ = rewrite_all(src, sha, fn)
    repo = new_repo(cid)
    import_objects(repo, src, head)
    return finish(cid, repo, head)


def append_block(cid, c):
    """Real history kept; extra commits stacked on top of HEAD but dated before HEAD (a naive faker run inside an existing repo)."""
    rng = random.Random(c["seed"])
    src, sha = source(c["source"])
    repo = new_repo(cid)
    import_objects(repo, src, sha)
    head = read_commit(repo, sha)
    name, email, tz = (head["author"][0], head["author"][1], head["author"][3]) if c.get("persona") is None else PERSONAS[c["persona"]]
    if isinstance(name, bytes):
        name, email = name.decode(), email.decode()
    end = c.get("end") or head["author"][2] - c["shift_days"] * DAY + 120 * DAY
    start = c.get("start") or head["author"][2] - c["shift_days"] * DAY
    dates = timeline(rng, c["block"], start, end, tz, c.get("hours", "evening"))
    ents = ls_tree(repo, sha)
    log = b""
    parent = [sha]
    for k, t in enumerate(dates, 1):
        log += ("- %s: %s\n" % (dt.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d"), rng.choice(GENERIC_MSGS))).encode()
        tree = mktree(repo, [e for e in ents if e[2] != c["file"]] + [("100644", hash_blob(repo, log), c["file"])])
        a = [name, email, t, tz]
        cm = a if c["dates"] == "both" else [name, email, FAKE_NOW + 7 * k, "+0000"]
        parent = [write_commit(repo, tree, parent, a, cm, rng.choice(GENERIC_MSGS))]
    return finish(cid, repo, parent[0])


def interleave(cid, c):
    """Real first-parent snapshots, shifted back, with invented commits slipped between them (padding)."""
    rng = random.Random(c["seed"])
    src, sha = source(c["source"])
    repo = new_repo(cid)
    import_objects(repo, src, sha)
    revs = git(["rev-list", "--reverse", "--first-parent", sha], src).decode().split()
    name, email, tz = PERSONAS[c["persona"]]
    off = c["shift_days"] * DAY
    parent, notes, prev_t = [], b"", None
    for i, h in enumerate(revs):
        x = read_commit(src, h)
        t = x["author"][2] - off
        if prev_t is not None:
            gap = t - prev_t
            for j in range(rng.randrange(0, 4) if gap > 3 * DAY else 0):
                ft = prev_t + int(gap * (j + 1) / 5) + rng.randrange(3600)
                notes += ("* %s\n" % rng.choice(GENERIC_MSGS)).encode()
                ents = [e for e in ls_tree(repo, parent[0]) if e[2] != "DEVLOG.md"] + [("100644", hash_blob(repo, notes), "DEVLOG.md")]
                a = [name, email, ft, tz]
                parent = [write_commit(repo, mktree(repo, ents), parent, a, a, rng.choice(GENERIC_MSGS))]
        ents = ls_tree(src, h)
        if notes:
            ents = [e for e in ents if e[2] != "DEVLOG.md"] + [("100644", hash_blob(repo, notes), "DEVLOG.md")]
        a = [name, email, t, tz]
        parent = [write_commit(repo, mktree(repo, ents), parent, a, a, x["msg"], x["encoding"])]
        prev_t = t
    return finish(cid, repo, parent[0])


# ---------------------------------------------------------------- real faker tools
FAKE_DT = r'''
import datetime as _dt, random, runpy, sys
class _FD(_dt.datetime):
    @classmethod
    def now(cls, tz=None):
        base = cls(2026, 12, 16, 10, 0, 0)
        return base if tz is None else base.replace(tzinfo=_dt.timezone.utc).astimezone(tz)
    @classmethod
    def today(cls):
        return cls(2026, 12, 16, 10, 0, 0)
_dt.datetime = _FD
random.seed(int(sys.argv[1]))
script = sys.argv[2]
sys.argv = [script] + sys.argv[3:]
runpy.run_path(script, run_name="__main__")
'''

SEED_JS = r'''
let s = Number(process.env.FAKE_SEED) >>> 0;
Math.random = function () {
  s = (s + 0x6D2B79F5) >>> 0; let t = s;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
require(process.env.TOOL_DIR + "/src/index.js")(JSON.parse(process.env.FGH_OPTS));
'''


def tool_env(c):
    name, email, tz = PERSONAS[c["persona"]]
    return env(TZ=c.get("tz", "UTC"), GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email,
               GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email,
               GIT_COMMITTER_DATE="@%d +0000" % FAKE_NOW)


def add_real_files(repo, c, e):
    """The fraudster drops a real project's files into the generated repo, dated one day after the last fake commit."""
    src, sha = source(c["real_files"])
    last = int(git(["log", "-1", "--format=%at"], repo).decode())
    arch = git(["archive", "--format=tar", sha], src)
    subprocess.run(["tar", "-x"], cwd=repo, input=arch, check=True)
    git(["add", "-A"], repo, e=e)
    git(["commit", "--quiet", "-m", "add project", "--date", "@%d" % (last + DAY)], repo, e=e)


def run_artiebits(cid, c):
    tdir, _ = tool("artiebits/fake-git-history")
    if not os.path.isdir(os.path.join(tdir, "node_modules")):
        sh("npm install --omit=dev --no-audit --no-fund --loglevel=error", tdir)
    d = os.path.join(WORK, "cases", cid)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    js = os.path.join(WORK, "seed_artiebits.js")
    open(js, "w").write(SEED_JS)
    e = tool_env(c)
    e.update(FAKE_SEED=str(c["seed"]), TOOL_DIR=tdir, FGH_OPTS=json.dumps(c["opts"]))
    sh(["node", js], d, e)
    repo = os.path.join(d, "my-history")
    if c.get("real_files"):
        add_real_files(repo, c, e)
    return finish(cid, repo)


def run_shpota(cid, c):
    tdir, _ = tool("Shpota/github-activity-generator")
    d = os.path.join(WORK, "cases", cid)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    drv = os.path.join(WORK, "fake_now_driver.py")
    open(drv, "w").write(FAKE_DT)
    sh([sys.executable, "-I", drv, str(c["seed"]), os.path.join(tdir, "contribute.py")] + c["args"], d, tool_env(c))
    repo = os.path.join(d, [x for x in os.listdir(d) if x.startswith("repository-")][0])
    if c.get("real_files"):
        add_real_files(repo, c, tool_env(c))
    return finish(cid, repo)


def run_aliifam(cid, c):
    tdir, _ = tool("aliifam/github-activity-generator")
    d = os.path.join(WORK, "cases", cid)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    code = open(os.path.join(tdir, "main.py")).read()
    code = re.sub(r"(?m)^total_day = \d+", "total_day = %d" % c["total_day"], code)
    code = re.sub(r"(?m)^commit_freq = \d+", "commit_freq = %d" % c["commit_freq"], code)
    code = re.sub(r"(?m)^variablity = \w+", "variablity = %s" % c["variability"], code)
    code = "\n".join(l for l in code.split("\n") if not re.search(r"git (remote|push|branch -M)", l))  # never push
    script = os.path.join(d, "main.py")
    open(script, "w").write(code)
    drv = os.path.join(WORK, "fake_now_driver.py")
    open(drv, "w").write(FAKE_DT)
    sh([sys.executable, "-I", drv, str(c["seed"]), script], d, tool_env(c))
    # main.py itself is committed too, as when a user runs the downloaded script inside the repo
    return finish(cid, d)


def run_gitfiti(cid, c):
    tdir, _ = tool("gelstudios/gitfiti")
    d = os.path.join(WORK, "cases", cid)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    sys.path.insert(0, tdir)
    import gitfiti  # noqa
    y, m, dd = c["start"]
    out = gitfiti.fake_it(gitfiti.IMAGES[c["image"]], dt.datetime(y, m, dd, 12), "someone", "art", "git@github.com",
                          "bash", c.get("offset", 0), c.get("multiplier", 1))
    lines = [l for l in out.split("\n") if not re.match(r"git (remote|pull|push)", l)]  # never push
    if c.get("into_source"):
        src, sha = source(c["into_source"])
        git(["clone", "--quiet", "--no-local", src, os.path.join(d, "art")], d)
        git(["checkout", "--quiet", "-B", "main", sha], os.path.join(d, "art"))
        git(["remote", "remove", "origin"], os.path.join(d, "art"))
        for b in git(["for-each-ref", "--format=%(refname:short)", "refs/heads/"], os.path.join(d, "art")).decode().split():
            if b != "main":
                git(["branch", "-D", b], os.path.join(d, "art"))
    open(os.path.join(d, "gitfiti.sh"), "w").write("\n".join(lines) + "\n")
    sh(["bash", "gitfiti.sh"], d, tool_env(c))
    return finish(cid, os.path.join(d, "art"))


FAMILIES = {"recommit": recommit, "replay": replay, "shift": shift, "prepend": prepend_block,
            "append": append_block, "interleave": interleave, "artiebits": run_artiebits,
            "shpota": run_shpota, "aliifam": run_aliifam, "gitfiti": run_gitfiti}

CASES = json.load(open(os.path.join(HERE, "constructed_cases.json")))


def main():
    want = set(sys.argv[1:])
    manifest_path = os.path.join(OUT, "manifest.json")
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
    failed = []
    for c in CASES:
        cid = c["id"]
        if want and cid not in want:
            continue
        try:
            res = FAMILIES[c["family"]](cid, c)
        except Exception as ex:  # keep going, report at the end
            failed.append(cid)
            print("FAIL", cid, ex, flush=True)
            continue
        res["fake_age_days"] = round((FAKE_NOW - res["earliest_author"]) / DAY, 1)
        res["earliest_author"] = dt.datetime.utcfromtimestamp(res["earliest_author"]).isoformat() + "Z"
        res["earliest_committer"] = dt.datetime.utcfromtimestamp(res["earliest_committer"]).isoformat() + "Z"
        manifest[cid] = dict(c, **res)
        print("OK", cid, res["n_commits"], res["bytes"], res["head"], flush=True)
        shutil.rmtree(os.path.join(WORK, "cases", cid), ignore_errors=True)
    json.dump(manifest, open(manifest_path, "w"), indent=1, sort_keys=True)
    print("failed:", failed)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
