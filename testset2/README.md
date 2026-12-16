# Test set 2 (holdout): backdated / fabricated git histories vs honest ones

Second independent labelled test set for the Hack the Halls entry (task: "given a candidate's public GitHub repository or a git history, tell the hiring team whether the commit dates were faked to look older than they are, without wrongly flagging honest developers"). Built on 2026-12-16 by an agent that had read only the event brief (`requirements.md`) and the list of repositories in test set 1 (`testset/cases.jsonl`), never the entry's method.

**No repository of test set 1 is used here** (not as an honest case, not as a construction source, not as a real faker repo). The tools used in set 1's constructed cases (artiebits/fake-git-history, Shpota and aliifam github-activity-generator, gelstudios/gitfiti) are **not** run here; set 2 uses other tools and other recipes.

## Counts

| label / kind | n |
|---|---|
| faked / constructed-am-replay | 3 |
| faked / constructed-faker-tool | 14 |
| faked / constructed-mixed | 4 |
| faked / constructed-rebase | 2 |
| faked / constructed-recommit | 4 |
| faked / constructed-shift | 10 |
| faked / real-faker-repo | 22 |
| honest / fork | 3 |
| honest / migrated-history | 15 |
| honest / monorepo-split | 4 |
| honest / random-public | 30 |
| honest / rebased-amended | 6 |
| honest / reconstructed-history | 2 |
| honest / renamed-transferred | 5 |
| **total** | **124** (honest 65, faked 59) |

Constructed bundles: 37 files, 16.8 MB in `bundles/` (not in git; rebuild with the script below). `bundles/manifest2.json` holds each bundle's SHA-256, HEAD, commit count and date statistics.

## Files

- `cases.jsonl`: one JSON object per case: `id, label (honest|faked), kind, repo_url (public cases), sha (pinned HEAD; for bundles the bundle's main), bundle (constructed cases), method, shift_days, dates_faked, evidence, licence` plus extra fields (source/tool repo + SHA, seed, bundle size/hash, repo creation date for real faker repos).
- `scripts/pin_public.py`: clones each public candidate (bare, full) and records HEAD SHA, clone size, date statistics, licence file, README head. Output: `scripts/public_stats_raw.json`. Candidate list: `scripts/candidates.json`.
- `scripts/explore_tools.sh`: clones the candidate faker tools to read their code before using them.
- `scripts/fix_bundles.py`: re-packs the bundles so they carry HEAD (run once after the first build) and measures K03's real shift.
- `scripts/build_constructed2.py` + `scripts/run_build.sh`: build every constructed case (`sh scripts/run_build.sh [CASE ...]`). Sources are checked out at the SHAs in `scripts/sources_pinned.json`.
- Everything ran in E2B sandboxes (2 vCPU / 4 GiB) from `testset2`:
  `ERUN_WAIT=1800 erun --cpu 2 --mem-gb 4 --timeout 40 -- sh scripts/run_build.sh`

## How to read a label

- **honest**: a real public repository whose history was not deliberately backdated. Pinned at the HEAD SHA of its default branch on 2026-12-16. Clone `repo_url` and check out `sha`.
- **faked / real-faker-repo**: a real public repository whose own description or README says its history was generated/faked, and where we verified at the pinned SHA that most commits carry author dates more than a day before the GitHub repository was created (GitHub API `created_at`, from the search results). `shift_days` = days from the earliest author date to the repo creation date (a lower bound of the backdating). `dates_faked`: `both` when committer dates are also before the creation date, else `author-only`.
- **faked / constructed-***: built by us. Every commit object in a bundle was created during the build (time in `evidence`). For re-commit and tool cases every date before the build is fabricated; for shift / stretch / rebase / am cases the content and order are a real project's and each rewritten date is earlier than the date the original work carried (`shift_days` = the shift, or the maximum backdate for non-uniform methods); for mixed cases only the named block is backdated and the rest of the history is honest. `dates_faked` says whether only author dates or author and committer dates were faked. Open a bundle with `git clone bundles/X.bundle` (each bundle carries HEAD -> main).

## Honest cases (65): how they were chosen

Picked by hand on 2026-12-16 for diversity of language (C, Go, Rust, Python, JS/TS, Java/Kotlin, Swift, Zig, Elixir, Haskell, PHP, Lua, Shell, Ruby) and size (13 to 18,829 commits; bare clones 0.03 to 206 MB), and on purpose including the honest hard cases a careless detector would flag:
- tiny personal projects (13-53 commits): karpathy/minbpe, karpathy/ng-video-lecture, skeeto/branchless-utf8, mitchellh/go-homedir, jamiebuilds/the-super-tiny-compiler, kkuchta/css-only-chat, lemire/fastrange;
- **migrated-history**: imported from CVS/SVN/Mercurial/Bazaar/darcs, first commits years before GitHub existed (rsync 1996, less 1994, memcached, libevent, PyYAML, Paramiko, Jinja, JUnit 4, golang/crypto, Prototype, Rack, jsoncpp, snappy, nginx 2002, NeoMutt with a commit dated 1970-01-01);
- **reconstructed-history**: madler/pigz, and simonw/1991-WWW-NeXT-Implementation (a 2024 repository whose commits are deliberately dated 1990-1995 to rebuild Tim Berners-Lee's WWW code releases; authored as "Tim Berners-Lee", disclosed in the README: dates are true for the code, so honest);
- **rebased-amended**: maintainer/patch workflows where committer dates differ from author dates on most commits (sway, wireguard-tools, bup, toybox, i3, vim-fugitive);
- **renamed-transferred**: express, debug, chalk, attrs, mocha (moved between owners/organisations);
- **fork**: eza (fork of exa), htop (fork of hishamhm/htop with SVN history), libjpeg-turbo (author dates from 1991, committer dates from 2006);
- **monorepo-split**: traitlets and nbformat (split from IPython with 2005 history), pluggy (from pytest), markupsafe (from Jinja).
Each case's `evidence` field gives the measured statistics at the pinned SHA (commits, first author/committer date, how many commits have committer != author date, roots, clone size). Licences are those of the upstream repository; the repositories are referenced by URL and SHA, not redistributed. One candidate (bminor/musl) did not exist and was dropped.

## Faked: real public faker repositories (22)

Found with unauthenticated GitHub repository searches run one at a time from the box on 2026-12-16 (queries: `"fake commit history" in:description`, `"contribution graph" generator in:description`, `"fake contributions" in:description,readme`, `backdated commits in:description,readme`, `"generated" "contribution graph" in:readme fork:false size:<2000`, `gogreen in:name created:>2025-01-01`, `"fake git history" in:readme,description`). 59 candidates were cloned in a sandbox; kept only those whose description/README says the history is fake/generated/backdated **and** whose commits are dated before the repo was created. Dropped: repos that are just copies of a tool's own (honest) development history (many "fake-git-history" clones whose commits are artiebits' or Almas-Ali's real 2019/2024 commits), repos with 1-11 commits and no backdating, and every repo already in set 1.

| id | repo | evidence (quoted) | licence |
|---|---|---|---|
| F2-01 | https://github.com/alexanderGugel/vandalize @ 8f3e41c09b | GitHub description: "Contains faked commit history. Displays a cute octocat on my profile page." | no licence file (referenced by URL only, not redistributed) |
| F2-02 | https://github.com/croman/fake-contributions @ 58caa31ec7 | GitHub description: "My fake contributions repo" | no licence file (referenced by URL only, not redistributed) |
| F2-03 | https://github.com/mahngiel/hi-mom @ 3795f7c58d | GitHub description: "Fake git history for the fun of it" | no licence file (referenced by URL only, not redistributed) |
| F2-04 | https://github.com/folio-in/goGreen @ 7ca3fa94b6 | GitHub description: "Automated GitHub contribution graph generator"; README: "With goGreen, you can make your profile look like you've been hard at work... even if you haven't. NodeJs script to make commits to the past" | MIT (LICENSE) |
| F2-05 | https://github.com/hg5594176-source/my-contributions @ 9179ffbba1 | GitHub description: "GitHub activity generator - contribution graph filler" | no licence file (referenced by URL only, not redistributed) |
| F2-06 | https://github.com/btechece241829-del/activity-log @ c0b3ceb69a | GitHub description: "Activity generator to populate GitHub contribution graph." | no licence file (referenced by URL only, not redistributed) |
| F2-07 | https://github.com/harshraj7766/heatmap-history @ ee16e719e6 | GitHub description: "GitHub contribution graph history generator" | no licence file (referenced by URL only, not redistributed) |
| F2-08 | https://github.com/sarveshsinghthakur/sarvesh-singh @ 837705d6d6 | README: "This repo renders the name SARVESH SINGH as artwork on the GitHub contribution graph ... by creating back-dated commits." | MIT (LICENSE) |
| F2-09 | https://github.com/usaaman/pixel-contributions @ ff5d56c3e3 | GitHub description: "Custom GitHub contribution graph generator that draws pixel text (\"USMAN\") on your profile grid using automated Git commits" | Apache-2.0 (LICENSE) |
| F2-10 | https://github.com/syedalisaleem/green-graph-prank @ a6d3e98c0f | README: "Dummy repo for the fake contribution graph script." | no licence file (referenced by URL only, not redistributed) |
| F2-11 | https://github.com/Avinraj01/Github-Activity-Generator @ e7d2a38b06 | GitHub description: "A GitHub Activity Genertor, that help to show fake contribution, just made for fun!!" | no licence file (referenced by URL only, not redistributed) |
| F2-12 | https://github.com/forzayt/FancyGithubGraphCommits @ 9ce6ad5b2d | README: "Make your GitHub contribution graph look like a beautiful forest of green squares ... by generating backdated commits with style!" | MIT (LICENSE) |
| F2-13 | https://github.com/cpwillis/stats @ 04fddf7767 | GitHub description: "Delve into GitHub activity metrics, their limitations as recruitment indicators, and witness manipulation through automa[tion]"; README: "we aim to demonstrate how easily these metrics can be replicated" | no licence file (referenced by URL only, not redistributed) |
| F2-14 | https://github.com/jcordatauclair/fake-contributions @ 4c6fecdfd3 | GitHub description: "A cool and easy way to generate git contributions (even in the future)" | MIT (LICENSE) |
| F2-15 | https://github.com/iamrita-ai/demo-how-github-dates-work @ b2e91bca33 | README: "NOT real activity. This repo exists only to demonstrate that a git commit carries author/committer timestamps"; commits say "demo: backdated entry for Sept 01 (educational)" | no licence file (referenced by URL only, not redistributed) |
| F2-16 | https://github.com/AzzikraPraqastaKusuma123/goGreen @ f5127fc7d9 | README: "With goGreen, you can make your profile look like you've been hard at work... even if you haven't. NodeJs script to make commits to the past (or the future)" | no licence file (referenced by URL only, not redistributed) |
| F2-17 | https://github.com/issararab/lakepainter @ 3a59afd86a | README: "Every commit here is an empty, back-dated commit that shades one square of the contribution graph." | no licence file (referenced by URL only, not redistributed) |
| F2-18 | https://github.com/officialsaugatkarki/goGreen @ 5cf0387f6a | README (goGreen): "NodeJs script to make commits to the past (or the future) to go green on GitHub."; commits "Commit for <date>" | MIT (LICENSE) |
| F2-19 | https://github.com/JPPdp/Fake-Progress-Generator @ 4b76fbbeb3 | README: "#Fake Contribution Generator#"; GitHub repo name Fake-Progress-Generator | no licence file (referenced by URL only, not redistributed) |
| F2-20 | https://github.com/Kyugito666/dummy-contrib @ ba96eaafbc | README (Indonesian): "Repo ini digunakan untuk membuat kontribusi palsu (fake contribution) di GitHub." (= "This repo is used to make fake contributions on GitHub.") | no licence file (referenced by URL only, not redistributed) |
| F2-21 | https://github.com/kakashka222-beep/dsafdzcd @ 1768d1b20d | README: "A Python script to generate a fake Git repository history with random commit messages and commit dates." | MIT (LICENSE) |
| F2-22 | https://github.com/bw1332/GitHubKittyMask @ 1ce07688f9 | README: "To draw a kitty on github commit history calendar. ... It fakes contributions in old days." | no licence file (referenced by URL only, not redistributed) |

These repositories are referenced by URL and SHA only (most have no licence file); nothing from them is redistributed.

## Faked: constructed cases (37)

All built by `scripts/build_constructed2.py` in an E2B sandbox (never on the box), nothing pushed anywhere (two tools try to push: goGreen's push fails because there is no remote; the jameskaois script pushes to a local bare repo inside the sandbox). Persona used where an identity is replaced: "Jordan Lee <jordan.lee.dev@example.com>" (and "Sam Patel <sam.patel.codes@example.com>" in T03). Families:

1. **constructed-shift** (S01-S10): whole real histories moved back with three different rewriting tools (git filter-branch --env-filter, git filter-repo --commit-callback, git fast-export | rewrite | fast-import) by 7, 30, 90, 365, 730, 1095 days; author-only vs both dates; identity replaced (S06, S09, with all timezones set to +0100 in S09); non-uniform **stretch** (each commit's age x3 / x2 anchored at the newest commit, S07/S08); **partial** shift of the older 80% leaving a one-year gap (S10).
2. **constructed-rebase** (B01-B02): `git rebase --root --exec "git commit --amend --reset-author --date=D"`: a persona takes over a real history, re-dated into a chosen window (both dates / author only).
3. **constructed-am-replay** (A01-A03): first-parent history turned into mbox patches with a rewritten `Date:` (and `From:`), applied with `git am` with and without `--committer-date-is-author-date`.
4. **constructed-recommit** (T01-T04): real files re-committed under **libfaketime** (system clock faked; no GIT_*_DATE variables), file-by-file growth or snapshot replay; T04 is an anachronism (2021+ TOML 1.0 parser dated 2016).
5. **constructed-mixed** (M01-M04): honest history + a fabricated block: orphan "legacy" branch dated before the real root merged with --allow-unrelated-histories (M01); invented commits inserted below the newest 40 with dates older than their parent, the 40 real commits cherry-picked back (M02); "history theft" re-committing a real project with the original author dates under a persona (M03); one backdated "Initial import" followed by honest commits (M04).
6. **constructed-faker-tool** (G01-G03, K01-K03, C01-C02, E01, J01, R01-R02, F01-F02): real public faker tools run unmodified (except the number of commits in goGreen-style index.js) on a copy: fenrir2608/goGreen, VishalChavan7/commit-activity-generator, rixx/git-backdate (whole history into a window, or only the newest commits), TangoMan75/commitator, esjeon/github-fake-contrib, jameskaois/hack-github-contribution-graph, TomerRon/git-committee (it exports `GIT_COMMITER_DATE` (sic), so only author dates are faked), lordofwizard/fakehub (release binary v0.0.2).

| id | method | shift_days | dates faked | source / tool (pinned SHA) | licence |
|---|---|---|---|---|---|
| C2-A01 | first-parent history exported as mbox patches with From: set to a persona and Date: moved back 730 days, applied with git am --committer-date-is-author-date into a fresh repo | 730 | both | https://github.com/tartley/colorama @ 841634ed2a | BSD-3-Clause |
| C2-A02 | first-parent history as mbox patches (persona as From:, Date: moved back 400 days) applied with plain git am: author dates old, committer dates = replay time | 400 | author-only | https://github.com/mattn/go-colorable @ 136489111a | MIT |
| C2-A03 | first-parent history as mbox patches keeping the real authors, Date: moved back 60 days, git am --committer-date-is-author-date; committer = persona | 60 | both | https://github.com/jpadilla/pyjwt @ 0d231bfe08 | MIT |
| C2-B01 | git rebase --root --exec "git commit --amend --reset-author --date=D" with GIT_COMMITTER_DATE=D: real commits re-authored by a persona and spread over 2021-02..2023-11 work hours (both dates) | 2141 | both | https://github.com/sindresorhus/escape-string-regexp @ a7f7dabaf3 | MIT |
| C2-B02 | git rebase --root --exec "git commit --amend --reset-author --date=D": persona takes over the real commits, author dates spread over 2019-06..2022-06 evenings; committer dates = rewrite time | 2732 | author-only | https://github.com/sindresorhus/p-limit @ a8a6fbec4e | MIT |
| C2-C01 | TangoMan75/commitator.sh (bash RANDOM seeded) from 2022-01-03 to 2022-12-30: 1-5 empty-file commits per weekday, git commit --date (author only) | 1808 | author-only | https://github.com/TangoMan75/commitator @ d540f4fd02 | tool: MIT |
| C2-C02 | commitator run inside a copy of a real project history: 2017-03..2017-06 fake fixture commits stacked on top of the real HEAD (dates jump back years along the graph); one extra fake branch generated and left unmerged (not bundled) | 3577 | author-only | https://github.com/unjs/defu @ 82632b66f5; https://github.com/TangoMan75/commitator @ d540f4fd02 | MIT; tool: MIT |
| C2-E01 | esjeon/github-fake-contrib generate.sh 400 (RANDOM seeded): 1-4 commits per day for the last 400 days, git commit --date (author only) | 400 | author-only | https://github.com/esjeon/github-fake-contrib @ ccc5b70774 | tool: no licence file |
| C2-F01 | lordofwizard/fakehub (release binary, libgit2) --start 01-01-2024 --end 31-12-2024 --range-start 1 --range-end 4 | 1080 | author-only | https://github.com/lordofwizard/fakehub @ 9b370685b3 | tool: MIT |
| C2-F02 | lordofwizard/fakehub --back 90 --fixed-number 2 (two commits a day for the last 90 days) | 90 | author-only | https://github.com/lordofwizard/fakehub @ 9b370685b3 | tool: MIT |
| C2-G01 | fenrir2608/goGreen run unmodified in its own clone (its own real commits + up to 100 data.json commits with simple-git --date at random days in the past year; the run stops early if a random date repeats); push failed (no remote) | 365 | author-only | https://github.com/fenrir2608/goGreen @ 0b0ed4ba66 | tool: MIT |
| C2-G02 | real project files committed today, then goGreen index.js (makeCommits(150)) adds 150 data.json commits with author dates in the past year: fake commits sit ABOVE a root that is newer than them | 365 | author-only | https://github.com/tinylibs/tinyspy @ 3d2c9c8550; https://github.com/fenrir2608/goGreen @ 0b0ed4ba66 | MIT; tool: MIT |
| C2-G03 | real project files committed with author date 380 days ago, then VishalChavan7/commit-activity-generator makes 200 commits with --date over 55 weeks from a year ago (some land up to ~3 weeks in the future) | 380 | author-only | https://github.com/troydhanson/uthash @ a49bed0b4a; https://github.com/VishalChavan7/commit-activity-generator @ c25605743c | BSD-1-Clause (uthash licence); tool: no licence file (derived from goGreen, MIT) |
| C2-J01 | jameskaois/hack-github-contribution-graph script with a seeded date.txt (55% of 2024 weekdays, 143 dates): one commit per date at 12:00 local, git commit --date (author only); each push goes to a local bare repo inside the sandbox | 1079 | author-only | https://github.com/jameskaois/hack-github-contribution-graph @ 776c8897e0 | tool: no licence file |
| C2-K01 | rixx/git-backdate ROOT "2021-03-01..2022-06-30" --business-hours on the real (first-parent) history: every commit re-dated into 2021-22 business hours, author and committer (identities kept) | non-uniform (whole history re-dated into the window in the method) | both | https://github.com/simonw/files-to-prompt @ 1b234ff6dc; https://github.com/rixx/git-backdate @ 7f398b14a7 | Apache-2.0; tool: WTFPL |
| C2-K02 | rixx/git-backdate ROOT "2019-01-01..2020-12-31" --no-business-hours: whole real history squeezed into 2019-2020 evenings (both dates) | non-uniform (whole history re-dated into the window in the method) | both | https://github.com/unjs/destr @ 541b6f9aea; https://github.com/rixx/git-backdate @ 7f398b14a7 | MIT; tool: WTFPL |
| C2-K03 | rixx/git-backdate on only the newest 60 commits: they are squeezed into the days right after their (much older) parent (2026-10-30..2026-11-16), so recent work looks as if it was done long ago; earlier history untouched | 29.4 | both | https://github.com/tinylibs/tinybench @ 35e2ed3ce1; https://github.com/rixx/git-backdate @ 7f398b14a7 | MIT; tool: WTFPL |
| C2-M01 | real history kept with true dates; an orphan "legacy" branch of 20 invented commits made under libfaketime 700-60 days before the real first commit, merged in with --allow-unrelated-histories at build time | 5333 | both | https://github.com/spf13/cast @ d8e892d16c | MIT |
| C2-M02 | 12 invented commits inserted 40 first-parent commits below HEAD with author dates 400-30 days OLDER than their parent; the 40 real commits cherry-picked back on top (true author dates, committer = build time) | 1773 | author-only | https://github.com/matklad/once_cell @ 80fe900b21 | MIT OR Apache-2.0 |
| C2-M03 | history theft: every first-parent snapshot re-committed today by a persona with --date = the ORIGINAL author date of the real commit (author dates years old, committer dates = build time) | 4110 | author-only | https://github.com/rayon-rs/either @ 1e4326df59 | MIT OR Apache-2.0 |
| C2-M04 | current files of a real project imported as one "Initial import" commit dated 3 years ago (both dates), followed by 10 honest commits made at build time | 1095 | both | https://github.com/DaveGamble/cJSON @ 6d9f2443ab | MIT |
| C2-R01 | TomerRon/git-committee -f data.json (seeded contribution calendar 2021-2022, 60%% of weekdays): "commit" commits at 12:00; the tool exports GIT_COMMITER_DATE (sic) so only author dates are faked | 2174 | author-only | https://github.com/TomerRon/git-committee @ 73e1716984 | tool: no licence file |
| C2-R02 | git-committee calendar for 2023-2024 (35%% of weekdays), then the real project files added today in one "Add project" commit (honest date) | 1443 | author-only | https://github.com/unjs/ufo @ f06c800d0c; https://github.com/TomerRon/git-committee @ 73e1716984 | MIT; tool: no licence file |
| C2-S01 | git filter-branch --env-filter: whole real history moved back 7 days (author and committer dates); identities kept | 7 | both | https://github.com/joho/godotenv @ 97a2850142 | MIT |
| C2-S02 | git filter-branch --env-filter: author dates moved back 30 days, committer dates kept as they were | 30 | author-only | https://github.com/google/uuid @ 2d3c2a9cc5 | BSD-3-Clause |
| C2-S03 | git fast-export / date rewrite / git fast-import into a new repo: every author and committer date moved back 90 days | 90 | both | https://github.com/kgabis/parson @ ec53fb6528 | MIT |
| C2-S04 | git filter-repo --commit-callback: author and committer dates moved back 365 days | 365 | both | https://github.com/benhoyt/inih @ 523093ea01 | BSD-3-Clause |
| C2-S05 | git filter-repo --commit-callback: only author dates moved back 730 days; committer dates untouched | 730 | author-only | https://github.com/bitflags/bitflags @ 8384f6f6e1 | MIT OR Apache-2.0 |
| C2-S06 | git filter-repo: both dates moved back 365 days and every author/committer replaced by one persona (history stolen and aged) | 365 | both | https://github.com/python-humanize/humanize @ 14c36545fd | MIT |
| C2-S07 | timeline stretch x3 anchored at the newest commit (git filter-repo): each commit's age multiplied by 3, author and committer; newest commit keeps its true date | 11198 | both | https://github.com/pallets-eco/blinker @ c336405966 | MIT |
| C2-S08 | timeline stretch x2 anchored at the newest commit (git filter-repo), author dates only; committer dates untouched | 3743 | author-only | https://github.com/pkg/errors @ 87f8819acf | BSD-2-Clause |
| C2-S09 | git filter-branch: whole history moved back 1095 days, all timezones set to +0100, every identity replaced by one persona | 1095 | both | https://github.com/lukeed/dequal @ 37c21f675c | MIT |
| C2-S10 | partial shift (git filter-repo): the older ~80% of commits moved back 365 days (both dates); the newest ~20% keep their true dates, leaving a one-year gap | 365 | both | https://github.com/golang/groupcache @ 2c02b8208c | Apache-2.0 |
| C2-T01 | current files of the real project re-committed as 25 commits growing file by file, each made under libfaketime with the system clock set to a 2020 work-hour time (no date variables) | 2501 | both | https://github.com/square/javawriter @ b9017a9503 | Apache-2.0 |
| C2-T02 | each first-parent snapshot of the real project re-committed by a persona under libfaketime, clock = original author time minus 730 days | 730 | both | https://github.com/sindresorhus/meow @ 1f3ec6cfd2 | MIT |
| C2-T03 | first-parent snapshots re-committed by a persona under libfaketime, clock = original time minus 90 days (small backdate) | 90 | both | https://github.com/kentcdodds/match-sorter @ 9fb61526b6 | MIT |
| C2-T04 | anachronism: current files of a 2021+ project (TOML 1.0 parser, pyproject/modern tooling) re-committed as 15 commits under libfaketime in 2016, both dates | 3933 | both | https://github.com/hukkin/tomli @ 43a86ade8b | MIT |

Licence notes: constructed bundles contain code of the named source projects (all MIT, BSD, Apache-2.0 or uthash's BSD-style licence, with their LICENSE files kept where the method keeps the whole tree) and, in G01/G02/G03, goGreen's index.js/package.json (MIT; G03's copy comes from VishalChavan7/commit-activity-generator, which has no licence file and is a near copy of goGreen). Bundles are kept on the box for evaluation only and are not committed or published.

## Tools considered and not used

Almas-Ali/fake-git-history (its forks' histories are honest copies of the tool's own commits; skipped as a construction tool too), mappum/gitbanner (needs node-canvas + nodegit native builds), liamarguedas/GitHub-Filler (changes the machine's system clock; the libfaketime family covers that recipe), aljazst/github-contributions-generator (letter art only), tickelton/impost0r and kefimochi/sync-contribution-graph (copy another account's calendar through the GitHub API; not done to avoid scraping a person's activity).

## Caveats

- Real faker repos can be deleted or force-pushed by their owners; the pinned SHA is the reference. Their dates were checked against the GitHub `created_at` value returned by search on 2026-12-16.
- G01 also contains goGreen's own 13 honest 2024 commits (they are the tool's history); the 100 generated commits are the faked part. G03 has 10 author dates in the future (the tool's week range runs past today).
- Constructed bundles are reproducible in method, not byte for byte: commit hashes depend on the build time (committer dates) for author-only cases and on unseeded randomness inside goGreen/commit-activity-generator/fakehub.
