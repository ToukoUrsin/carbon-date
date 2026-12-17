# Test set 4: realistic portfolios (labels by construction)

60 cases for measuring the error rates of a backdated-history detector: 30 real portfolio-style
public repositories as they are (**honest**) and, for each of the same 30 projects, a copy whose
git history was rebuilt to look 3-5 years older (**backdated**). This is the realistic case from
the brief (North Korean IT-worker schemes that pad a candidate's GitHub): author and committer
dates are both moved, they fall on ordinary weekdays and working hours with gaps, and the
messages are the project's own or ordinary ones, so a plain reading of `git log` sees nothing odd.

Built 2026-12-17 by an agent that has not seen the detector. Labels come from construction, not
from judgement: H4-NN is the untouched upstream history, B4-NN is our rebuilt copy.

## Files

- `build.py`: one deterministic Python 3 script (stdlib + git only) that builds every bundle.
- `cases.jsonl`: 60 rows: `id, label, kind, repo_url, sha, bundle, method, shift_days, licence`.
  `kind` is `real-portfolio` (honest) or `backdated-replay` (backdated). `bundle` paths are
  relative to this folder (`bundles/<id>.bundle`) and exist only after `build.py` has run.
- `build_report.jsonl` (written by the run): per case the commit count, new first/last date,
  final-tree check, weekday share and bundle head SHA.

## How to run

```sh
cd testset4
python3 build.py --plan                    # rewrite cases.jsonl only (no network)
nice -n 10 python3 build.py --jobs 6       # fetch 30 repos at the pinned SHAs, write 60 bundles
python3 build.py --only H4-21,B4-21 --out /tmp/ts4   # one pair into another folder
```

Needs git >= 2.30 and network access to github.com (public, no token). Total download is about
68 MB (sum of the 30 repository sizes); every step is git plumbing (no checkout), so a full run
should take a few minutes. A failed project does not stop the others; the exit code is 1 if any
failed. Open a case with `git clone bundles/B4-07.bundle b407`.

## Selection (honest cases)

Found with GitHub search on 2026-12-17: owner is a user (not an organisation), created on GitHub
2024-01-01..2026-10-31, MIT licence, 100 KB-20 MB, a lock file at the root (package-lock.json,
yarn.lock, poetry.lock, uv.lock, requirements.txt with only `==` pins, go.mod/go.sum or
Cargo.lock), 15-250 commits, one main author, first commit within ~6 weeks of the GitHub creation
date (so the honest history is not itself an obvious import or backdate), no Git LFS, not in test
sets 1-3. Mix: 8 TypeScript, 6 JavaScript, 6 Python, 5 Go, 5 Rust; created 2024 (8), 2025 (14),
2026 (8). HEAD SHAs pinned on 2026-12-17; the build fetches exactly those SHAs.

| ids | repository | pinned SHA | language | type | created | lock file | backdating method | shift_days |
|---|---|---|---|---|---|---|---|---|
| H4-01 / B4-01 | [laubonghaudoi/subtitle-editor](https://github.com/laubonghaudoi/subtitle-editor) | `65b0f194fc86` | TypeScript | web app | 2025-01-03 | package-lock.json | replay | 1402 |
| H4-02 / B4-02 | [AtotheY/Linktree-nextjs-supabase-template](https://github.com/AtotheY/Linktree-nextjs-supabase-template) | `83eea72da38d` | TypeScript | web app | 2024-10-08 | package-lock.json | split | 1527 |
| H4-03 / B4-03 | [Sahil-Sharma-23/supa-next-shad-auth](https://github.com/Sahil-Sharma-23/supa-next-shad-auth) | `c387f3dada6e` | TypeScript | web app | 2024-06-11 | package-lock.json | replay | 1411 |
| H4-04 / B4-04 | [AlbertHernandez/nestjs-hexagonal-architecture-example](https://github.com/AlbertHernandez/nestjs-hexagonal-architecture-example) | `dbb23feceb11` | TypeScript | API | 2024-03-24 | package-lock.json | split | 1138 |
| H4-05 / B4-05 | [halitsever/nest-cloudflare-turnstile](https://github.com/halitsever/nest-cloudflare-turnstile) | `2aca13f937f9` | TypeScript | API middleware | 2024-08-26 | package-lock.json | replay | 1279 |
| H4-06 / B4-06 | [tinyfroggy/twlint](https://github.com/tinyfroggy/twlint) | `33e05466bdbe` | TypeScript | CLI | 2026-04-10 | package-lock.json | split | 1282 |
| H4-07 / B4-07 | [baktakt/plcr-studio](https://github.com/baktakt/plcr-studio) | `32625203b84c` | TypeScript | web app | 2025-12-30 | package-lock.json | replay | 1600 |
| H4-08 / B4-08 | [ftaricano/mcp-onedrive-sharepoint](https://github.com/ftaricano/mcp-onedrive-sharepoint) | `be9f30b682ab` | TypeScript | CLI + MCP server | 2025-10-08 | package-lock.json | split | 1211 |
| H4-09 / B4-09 | [marksantiago290/Real-time-Forex-MERN](https://github.com/marksantiago290/Real-time-Forex-MERN) | `4561ae6bf194` | JavaScript | web app | 2024-12-30 | package-lock.json | replay | 1231 |
| H4-10 / B4-10 | [seedy60/fuse](https://github.com/seedy60/fuse) | `7a0a889de014` | JavaScript | web app | 2026-04-21 | package-lock.json | split | 1608 |
| H4-11 / B4-11 | [yafira/fluoro](https://github.com/yafira/fluoro) | `ff1b3aed342b` | JavaScript | web app | 2026-09-27 | package-lock.json | replay | 1428 |
| H4-12 / B4-12 | [ahmedabbas52233-a11y/Secure-Cave](https://github.com/ahmedabbas52233-a11y/Secure-Cave) | `3e9381264f1d` | JavaScript | web app | 2026-06-16 | package-lock.json | split | 1684 |
| H4-13 / B4-13 | [CGG888/channel-sentinel](https://github.com/CGG888/channel-sentinel) | `f9d6f769e579` | JavaScript | web app | 2025-05-24 | package-lock.json | replay | 1761 |
| H4-14 / B4-14 | [Stijnus/dsh-moodboard](https://github.com/Stijnus/dsh-moodboard) | `4c86eb8afc99` | JavaScript | web app | 2026-10-25 | package-lock.json | split | 1353 |
| H4-15 / B4-15 | [TiagoMauricio/pexa](https://github.com/TiagoMauricio/pexa) | `b1f6b97e2956` | Python | API | 2025-08-04 | requirements.txt | replay | 1390 |
| H4-16 / B4-16 | [vorniches/tapnote](https://github.com/vorniches/tapnote) | `791148aeb371` | Python | web app | 2025-01-25 | requirements.txt | split | 1606 |
| H4-17 / B4-17 | [Reginleif86/proxtagger](https://github.com/Reginleif86/proxtagger) | `72c729411378` | Python | web app | 2025-03-29 | requirements.txt | replay | 1318 |
| H4-18 / B4-18 | [avibn/telegram-downloader](https://github.com/avibn/telegram-downloader) | `a4542e1f64be` | Python | bot | 2024-05-30 | uv.lock | split | 1315 |
| H4-19 / B4-19 | [nachoal/ai-fleet](https://github.com/nachoal/ai-fleet) | `59389c25b3b6` | Python | CLI | 2025-05-31 | uv.lock | replay | 1750 |
| H4-20 / B4-20 | [jman4162/slopscore](https://github.com/jman4162/slopscore) | `ef9911f17863` | Python | CLI | 2026-06-24 | uv.lock | split | 1456 |
| H4-21 / B4-21 | [idsulik/swama](https://github.com/idsulik/swama) | `516b1875c255` | Go | CLI | 2024-09-15 | go.mod | replay | 1522 |
| H4-22 / B4-22 | [worlpaker/gitty](https://github.com/worlpaker/gitty) | `7a5d1e313596` | Go | CLI | 2024-05-01 | go.mod | split | 1589 |
| H4-23 / B4-23 | [yuucu/todotui](https://github.com/yuucu/todotui) | `7aa9d6365fd6` | Go | TUI | 2025-05-29 | go.mod | replay | 1160 |
| H4-24 / B4-24 | [Maksim-Gr/kkon](https://github.com/Maksim-Gr/kkon) | `f47419faaa10` | Go | CLI | 2025-04-27 | go.mod | split | 1786 |
| H4-25 / B4-25 | [gkoos/eris](https://github.com/gkoos/eris) | `3feef4e16748` | Go | CLI | 2026-07-07 | go.mod | replay | 1119 |
| H4-26 / B4-26 | [sfeSantos/mockiapi](https://github.com/sfeSantos/mockiapi) | `c205d1e46819` | Rust | web server | 2025-03-22 | Cargo.lock | split | 1804 |
| H4-27 / B4-27 | [SamuelSchlesinger/tshts](https://github.com/SamuelSchlesinger/tshts) | `b511e45bbd82` | Rust | TUI | 2025-05-31 | Cargo.lock | replay | 1271 |
| H4-28 / B4-28 | [vladkens/badges](https://github.com/vladkens/badges) | `94c15b0d4e3b` | Rust | web service | 2025-02-13 | Cargo.lock | split | 1733 |
| H4-29 / B4-29 | [lucascampos42/DevStation](https://github.com/lucascampos42/DevStation) | `200e382f67de` | Rust | desktop app | 2025-09-26 | Cargo.lock | replay | 1654 |
| H4-30 / B4-30 | [byAbas/archgram](https://github.com/byAbas/archgram) | `1308dff84dfa` | Rust | CLI | 2026-09-28 | Cargo.lock | split | 1288 |

## How the backdated copies are made

Every backdated case has a fixed seed (`sha256("testset4:" + id)`); `shift_days` is the first draw
and is uniform in 1095-1825 days.

- **replay** (odd ids): every first-parent commit of the real project, oldest first, is re-made
  with `git commit-tree` using that commit's exact tree, so all files, lock files included, are
  byte-identical to the real project at each step. Author name, email and message are the real
  ones; AI-assistant trailers (`Co-authored-by: Claude/Copilot/...`, "Generated with Claude Code")
  are removed, as a careful forger would. Merges are flattened to their first-parent tree.
- **split** (even ids): the real final tree is cut into 25-60 commits (fewer only if the project has
  fewer files): setup files first, then source folder by folder, assets, tests, docs and CI last.
  A manifest and its lock file always land in the same commit. Messages are ordinary ("Initial
  commit", "Add dependencies", "endpoints: initial implementation", "Add tests for x", "Add CI
  workflow"). Identity is the project's main author. The last commit's tree equals the real HEAD
  tree (the script asserts this).
- **timeline** (both): starts `shift_days` before the real first commit and ends 1-6 days before the
  real HEAD's date. Commits come in sessions of 1-5, minutes apart; sessions are separated by
  heavy-tailed (lognormal) gaps, so there are quiet months and busy weeks; ~88% of weekend sessions
  are moved to a weekday; start hours are 9-17 local (18% evenings 19-21), in the main author's
  most common UTC offset from the real history. `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` are
  both set; they are equal except in ~8% of commits where the committer is 4-300 s later (as an
  amend or rebase leaves). Dates strictly increase.
- No GPG signatures, no tags, one branch named like the real default branch, HEAD included in the
  bundle.

Determinism: same pinned input, same script, same commit SHAs (checked: two runs of B4-21 gave the
same head `1b433dbb9608`). Bundle bytes may differ between git versions; compare
`git bundle list-heads`, not file hashes.

What is deliberately left as in reality: file contents. A backdated copy can therefore carry
anachronisms a forger would also carry (dependency versions in lock files that did not exist yet
on the new dates, copyright years, tool names), which is the honest test of a detector. GitHub
metadata (repository creation date, stars, forks, pushed-at) is not in a bundle.

## Test before the full run

Tested on 2026-12-17 in `scratch/` with one small repository (idsulik/swama, 45 commits, 0.1 MB),
nice -n 10: H4-21 bundle = upstream history at the pinned SHA; B4-21 replay = 44 commits from
2020-07-16 to 2024-10-30 (+0300), 93% weekdays, 7 commits with committer seconds after author,
final tree identical to upstream; the same case forced to split = 25 commits, go.mod and go.sum
in one commit, final checkout identical to upstream (`diff -r`). The full 60-case build has not
been run yet.

## Limits

- "Honest" means as found upstream on 2026-12-17; we checked the first commit is near the GitHub
  creation date and the project has one main author, but we cannot prove no upstream history was
  edited.
- The honest and backdated copy of a project share all file contents, so per-project leakage is
  possible if a method learns from one and is tested on the other; evaluate with pairs kept
  together.
- Ids reveal the label (H/B); hand the method shuffled, renamed bundles if it must not see them.

## Licences

All 30 repositories are MIT licensed (GitHub licence detection, LICENSE file in each repository and
therefore in each bundle). The backdated bundles are derived copies made only to evaluate a
detector; keep them in the evaluation folder and do not publish them as anyone's project. The
script and this README: MIT, same as the entry.
