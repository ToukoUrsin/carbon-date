# Carbon Date

**Is this GitHub history as old as it looks?** Carbon Date checks every commit of a public repository against clocks its author cannot set, and shows each commit that was recorded before something inside it existed, with the public record that proves it.

Live: **https://hk-hackthehalls.fly.dev** · Challenge area: **Resume and profile authenticity** ("flag fabricated work history by checking claims against legitimate public records, commits and publications") · Hack the Halls (DevSpot), "Prove the Candidate Is Real".

## What it finds

Two kinds of evidence, each with its source, never a verdict about a person:

- **Questions: a history written after the work.** Most fake portfolios are generated: hundreds of commits that show dates spread over years but were all recorded in one sitting, timestamps typed by a script (the same second on every day), whole histories shifted by a fixed number of days, messages in the format of public contribution-graph tools. These catch most fakes. Honest people move and rebuild repositories too, so the report shows the pattern and asks the candidate instead of judging.
- **Proof: a commit recorded before something inside it existed.** A lock file pins exact package versions, and npm (with its file hash checked), PyPI, crates.io and the Go proxy record when each version was first published; config files name tool versions with public release dates; a licence names a copyright year. A commit dated before any of these is impossible, whatever its message says. It catches the careful faker whose git log looks normal. One or two such commits can also come from an owner who rewrote their own history later and kept the old dates, so a report turns red only at three or more; fewer is a question. On the real-world held-out set below, the questions did all the catching and the proof none; proof is for the careful fake (test set 4).
- **Never a finding:** commits with nothing to date (most commits); rebased or cherry-picked commits whose commit date (as opposed to the author date) fits their contents; npm packages whose file hash cannot be checked (a local package can share a public name).

## Measured error rates

Three labelled test sets were written by separate agents from the challenge brief alone and committed before the method ran on them. [testset/](testset/) and [testset2/](testset2/) (real repositories plus constructed fakes) were used while building. [testset3/](testset3/) (58 real public repositories) is the held-out set: first run with the method frozen in the commit before, re-run once after fixing a bug that skipped files (same numbers). [testset4/](testset4/) (careful backdated portfolios) came last. After it, one rule changed: red needs three impossible commits (two honest projects there had one and two). All four sets were regraded with that rule; only those two changed, from red to amber.

| Method (real-world held-out set, 58 repositories) | Faked histories caught | Honest histories wrongly flagged |
|---|---|---|
| Carbon Date | 13 of 15 | 0 of 43 |
| Carbon Date, proof only (contents newer than their date) | 0 of 15 | 0 of 43 |
| A strong AI model reading the same git log (claude-sonnet-4-6) | 15 of 15 | 1 of 43 |
| Rule of thumb: author and commit dates 7+ days apart | 9 of 15 | 4 of 43 |

Held-out set of 58 real public repositories chosen and labelled by a separate agent from the challenge brief alone (testset3/ in the repository), first run with the method frozen in the commit before; re-run once after a fix for skipped files (same numbers) and regraded with the three-commit rule (no change). Honest ones include junior portfolios, histories imported from SVN, Bitbucket and GitLab, cherry-picked forks, monorepo imports and restored archives (MS-DOS, Apollo-11). Faked ones were made with public contribution-graph tools. On the two larger development sets with constructed fakes (also labelled by separate agents, but used while building), the same method caught 40 of 61 and 37 of 59, with 1 of 61 and 1 of 65 honest histories flagged.

| Method (careful backdated portfolios, 60 histories) | Backdated portfolios caught | Honest portfolios flagged |
|---|---|---|
| Carbon Date | 30 of 30 | 2 of 30 |
| Carbon Date, proof only (red: three or more commits newer than their date) | 30 of 30 | 0 of 30 |
| A strong AI model reading the same git log (claude-sonnet-4-6) | 4 of 30 | 0 of 30 |
| Rule of thumb: author and commit dates 7+ days apart | 0 of 30 | 0 of 30 |

Test set 4 (testset4/): 30 real portfolio repositories created in 2024-2026, each with a lock file, and for each a copy re-dated 3-5 years older with ordinary-looking author and commit dates, built by a separate agent with a fixed seed. The lead specified the recipe (lock files kept, both dates moved), so this measures the proof check on the case it is built for, not how common that case is. The 2 honest repositories flagged were checked by hand: one and two of their commits really contain package versions published after the commit date (their owners rewrote the history later and kept the old dates). They get a question (amber), not proof: since this set, red needs three such commits, and every faked history in all four sets had three or more. All sets were regraded with that rule (carbon/eval/regrade.py).

Reproduce the held-out numbers: `cd carbon && python3 eval/run_eval.py ../testset3 eval/final-s3.json` (clones the pinned repositories), then `python3 eval/score.py eval/final-s3.json eval/llm-h3.json` and `python3 eval/make_numbers.py`. Development sets: build their bundles with the scripts in testset*/ first. Every number in the app, this README, the film and the submission text comes from [numbers.json](numbers.json).

What failed first: on the first test set the first version wrongly flagged 5 of 61 honest histories. The causes were PyPI files re-uploaded years after release, Node.js 0.x releases missing from the release index, the Go source tree naming its next version months early, and maintainers rebasing old commits with their original dates kept. Each fix is in the code with a comment; the held-out set was run only after that.

## In the wild

We searched GitHub for repositories created since March 2025 (7,583 returned) and kept those with at least 3 commits whose author and commit dates are both more than a year older than the repository: 50. Carbon Date checked 49 (1 too large): 46 consistent, 2 with nothing to date, 0 asked about, and 1 proven backdated: a portfolio created on 19 July 2026 whose 224 commits dated 19 July to 7 September 2022, exactly four years earlier, run a GitHub Actions workflow on Node.js 20, which was released in April 2023. Its author and commit dates agree, so the date-gap rule and the question checks see nothing. We do not name it: its owner has not been asked. Rerun: `python3 carbon/eval/wild_scan.py`, then `python3 carbon/eval/wild_check.py wild-candidates.jsonl wild-results.jsonl` (lookups GitHub rate-limits are skipped, and the search returns different repositories each day).

## Privacy and consent

- Reads public repositories and public package registries only. No camera, voice, ID, IP address or biometric data.
- Stores the report (commit hashes, dates, package names) for 30 days so the same link shows the same result, then deletes it; nothing about the person. The demo examples stay.
- The candidate gets the same report through a link ("Ask the candidate"), so they can answer the hiring team about any commit before anyone decides anything. The tool never says "fake" or "fraud".

## For a five-person hiring team

Paste a candidate's GitHub account (your browser asks GitHub for their 10 largest repositories of their own, not forks, and checks each) or one repository URL. On any GitHub page you can also put `hk-hackthehalls.fly.dev/` in front of `github.com` in the address bar. No account, no install, no setup.

### From an applicant tracking system or a script

```bash
curl -s -X POST https://hk-hackthehalls.fly.dev/api/check -H 'content-type: application/json' -d '{"repo":"github.com/owner/name"}'
# -> {"id": "..."}; then poll:
curl -s https://hk-hackthehalls.fly.dev/api/check/<id>    # state, progress, report.summary.level = red | amber | green | grey
```
The API takes one repository per call; for an account, list its repositories with GitHub's API and send each. Every report has a link (`/r/owner/name`) to paste into a candidate's ATS notes.

## A real case

`GithubRealFan/ninja-trader-8` belongs to an account listed in The Raven File's report "DPRK IT workers unveiled" (28 Aug 2025, https://theravenfile.com/2025/08/28/dprk-it-workers-unveiled/) among suspected North Korean IT-worker accounts. Its public history shows 976 commits dated from November 2017 to April 2023 that were all recorded between 15:17 and 15:32 UTC on 1 May 2023, with messages in the format of a public contribution-graph generator ("Contribution: 2023-04-27 20:00"). Carbon Date reads only that public history.

## Architecture

- `carbon/analyze.py`: the analyzer (Python standard library + git). Partial clone (`--filter=blob:none`), reads only lock files and config files, looks up registries with a cache, writes a per-commit report.
- `carbon/server.py`: a small JSON API and the static app; one background worker per machine.
- `web/`: the app (React + TypeScript, Vite). The graph shows each commit twice on one time axis: where its date puts it, and where the clocks say it belongs.
- `carbon/data/toolchain.json`: built by `carbon/build_toolchain.py` from nodejs.org, endoflife.date and the official release histories.
- `film/`: the demo film (Blender scenes rendered with Cycles, captures of the live app, edit script).
- Deployed on Fly.io (one small machine that sleeps when idle).

## What is real, synthetic or simulated

- Real: every public repository in the examples and test sets, the registry dates, the Raven File case.
- Synthetic, labelled where it appears: `example/backdated-portfolio`, a demo repository built by `carbon/make_seeds.py` (a small Express app whose 48 commits were given 2019-2021 dates). The constructed fakes in the test sets are built by the scripts next to them.

## Limits

- It proves that a date is impossible; it never proves a history is honest.
- Repositories without lock files or tool versions cannot be dated by the proof check.
- Someone who knows about the check can pin old package versions or remove lock files.
- A computer with a wrong clock can produce an impossible date honestly.
- The live demo runs a quick check: the newest 1,500 commits of the default branch (older padding in a longer history is not checked), a sample of each config file's versions, and the package lookups it can finish within its time budget; a check takes one to two minutes (the report says when it is partial; skipped files can only hide findings). Repositories over 600 MB are refused. The evaluation ran the full check.
- Commits dated before 1980 get a question: no version control in use today existed then, so such dates are typed in (archives of old code do this honestly).

## Disclosure

Everything here was made during the hackathon (first commit 16 Dec 2026). Third-party tools: git, Python, React, Vite, Blender, ffmpeg, Kokoro TTS, the public npm, PyPI, crates.io and Go proxy APIs, GH Archive via the ClickHouse public playground (research only). Built by AI agents (Claude) run by Touko Ursin.

License: MIT.
