# Carbon Date

**Is this GitHub history as old as it looks?** Carbon Date checks every commit of a public repository against clocks its author cannot set, and shows each commit that was recorded before something inside it existed, with the public record that proves it.

Live: **https://hk-hackthehalls.fly.dev** · Challenge area: **Resume and profile authenticity** ("flag fabricated work history by checking claims against legitimate public records, commits and publications") · Hack the Halls (DevSpot), "Prove the Candidate Is Real".

## What it finds

- **Dated before its contents existed (proof).** A lock file pins exact package versions. npm, PyPI, crates.io and the Go module proxy record when each version was first published (for npm the lock file's tarball hash must match the registry's). A commit whose *commit date* is more than 48 hours before the publication of something it pins was recorded before its contents existed. Config files that name Node.js, Python, Go or Rust versions are dated the same way from official release histories (earliest preview, to stay on the safe side).
- **History written after the work (context, not proof).** Many commits showing dates spread over weeks or years that were all recorded within one hour; a whole history shifted by the same number of days; the same time of day to the second on 14+ days; commit messages that match public contribution-graph tools. Honest history tools can do some of this, so the report says so and asks the candidate.
- **Never a finding:** commits with no lock files or tool versions (most commits); rebased or cherry-picked commits (old author date, new commit date); commits rebased with their old dates kept (recorded before their own parents).

## Measured error rates

Two labelled test sets were written by separate agents from the challenge brief alone and committed before the method ran on them ([testset/](testset/), [testset2/](testset2/)). The second one is a held-out set run once, with the method frozen in the commit before.

| Method (real-world held-out set, 58 repositories) | Faked histories caught | Honest histories wrongly flagged |
|---|---|---|
| Carbon Date | 13 of 15 | 0 of 43 |
| A strong AI model reading the same git log (claude-sonnet-4-6) | 15 of 15 | 1 of 43 |
| Rule of thumb: author and commit dates 7+ days apart | 9 of 15 | 4 of 43 |

Held-out set of 58 real public repositories chosen and labelled by a separate agent from the challenge brief alone (testset3/ in the repository), run once with the method frozen in the commit before. Honest ones include junior portfolios, histories imported from SVN, Bitbucket and GitLab, cherry-picked forks, monorepo imports and restored archives (MS-DOS, Apollo-11). Faked ones were made with public contribution-graph tools. On the two larger development sets with constructed fakes (also labelled by separate agents, but used while building), the same method caught 40 of 61 and 38 of 59, with 1 of 61 and 1 of 65 honest histories flagged.

Reproduce: `python3 carbon/eval/run_eval.py testset2-dir out.json` (needs the bundles from `testset2/build_*.py`), then `python3 carbon/eval/score.py out.json llm.json` and `python3 carbon/eval/make_numbers.py`. Every number in the app, this README, the film and the submission text comes from [numbers.json](numbers.json).

What failed first: on the first test set the first version wrongly flagged 5 of 61 honest histories. The causes were PyPI files re-uploaded years after release, Node.js 0.x releases missing from the release index, the Go source tree naming its next version months early, and maintainers rebasing old commits with their original dates kept. Each fix is in the code with a comment; the held-out set was run only after that.

## Privacy and consent

- Reads public repositories and public package registries only. No camera, voice, ID, IP address or biometric data.
- Stores the report (commit hashes, dates, package names) so the same link shows the same result; nothing about the person.
- The candidate gets the same report through a link ("Ask the candidate") and can explain any commit before anyone decides anything. The tool never says "fake" or "fraud".

## For a five-person hiring team

Paste a candidate's GitHub account (it checks their 8 most recently updated repositories of their own) or one repository URL. On any GitHub page you can also put `hk-hackthehalls.fly.dev/` in front of `github.com` in the address bar. No account, no install, no setup.

### From an applicant tracking system or a script

```bash
curl -s -X POST https://hk-hackthehalls.fly.dev/api/check -H 'content-type: application/json' -d '{"repo":"github.com/owner/name"}'
# -> {"id": "..."}; then poll:
curl -s https://hk-hackthehalls.fly.dev/api/check/<id>    # state, progress, report.summary.level = red | amber | green | grey
```
Every report has a stable link (`/r/owner/name`) to paste into a candidate's ATS notes.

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
- The live demo runs a quick check: the newest 800 commits of the default branch, a sample of each config file's versions, and the package lookups it can finish within about a minute (the report says when it is partial; skipped files can only hide findings). The evaluation ran the full check.

## Disclosure

Everything here was made during the hackathon (first commit 16 Dec 2026). Third-party tools: git, Python, React, Vite, Blender, ffmpeg, Kokoro TTS, the public npm, PyPI, crates.io and Go proxy APIs, GH Archive via the ClickHouse public playground (research only). Built by AI agents (Claude) run by Touko Ursin.

License: MIT.
