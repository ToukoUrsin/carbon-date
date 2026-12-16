# Independent labelled test set: backdated / fabricated git histories

Written on 2026-12-16 **before the entry's method ran**, by an agent that had not seen the method. Inputs were only the
event brief (`requirements.md`) and the task statement: *given a candidate's public GitHub repository (or a git
history), tell the hiring team whether the commit dates were faked to look older than they are, without wrongly
flagging honest developers.* The brief weighs false flags on real candidates heavily, so the honest half is full of
histories that look odd for honest reasons.

**122 cases: 61 honest, 61 faked.**

| label | kind | count |
|---|---|---|
| honest | random-public | 31 |
| honest | migrated-history | 13 |
| honest | monorepo-import | 2 |
| honest | renamed-transferred | 5 |
| honest | fork | 5 |
| honest | rebased-amended | 3 |
| honest | reconstructed-history | 1 |
| honest | recreated | 1 |
| faked | real-faker-repo | 12 |
| faked | constructed-recommit | 13 |
| faked | constructed-shift | 18 |
| faked | constructed-mixed | 6 |
| faked | constructed-faker-tool | 12 |

Constructed bundles: 49 files, 13.6 MB in total (`bundles/`, not committed to the entry repo).

## Files

| file | what |
|---|---|
| `cases.jsonl` | one case per line: `id, label, kind, repo_url, sha, bundle, method, shift_days, evidence, licence` plus `dates_faked`, `stats` (public cases), `source_repo/source_sha/tool_repo/tool_sha/seed/bundle_bytes/bundle_sha256` (constructed cases) |
| `pins.json` | every public repo used (honest, real faker, constructed sources, faker tools) with the SHA pinned on 2026-12-16 |
| `constructed_cases.json` | the parameters of every constructed case (the "script + seed") |
| `build_constructed.py` | builds `bundles/<id>.bundle` and `bundles/manifest.json` from the two files above |
| `verify_public.py` | treeless-clones every public case at its pinned SHA and writes `public_stats.json` |
| `public_stats.json` | per public case: commits, merges, roots, earliest author/committer dates, share of commits with author != committer date, largest committer-minus-author gap, commits authored/committed before their parent |
| `bundles/` | constructed cases (only in `testset/bundles/`) |

Use a case: public ones with `git clone <repo_url> && git -C <dir> checkout <sha>` (or the GitHub API at that SHA);
constructed ones with `git clone bundles/<id>.bundle <dir>` (branch `main`, HEAD = `sha`).

## Labels

- **honest**: a well-known or ordinary public repository whose history nobody has reason to think was backdated.
  This is a judgement, not a proof: the labels rest on the projects' public standing (famous upstream projects,
  documented migrations, GitHub fork metadata) and on the per-repo statistics in `public_stats.json`.
- **faked**: dates were made to look older than they are. For real faker repos this rests on the repo's own README
  plus the tool's fingerprint in the history; for constructed cases it is true by construction.
- `shift_days`: how much older the fake dates claim to be.
  shift family: the exact shift. prepend/append/interleave: the design parameter of the faked block (see `method`).
  recommit, replay and faker-tool cases: days between the earliest fake author date and the real build time
  (FAKE_NOW = 2026-12-16T10:00:00Z). Real faker repos: the largest committer-minus-author gap (author-only tools) or
  the days between the earliest commit and the repo's creation (a lower bound, for the tool that fakes both dates).
- `dates_faked`: `both` (GIT_AUTHOR_DATE and GIT_COMMITTER_DATE), `author-only` (committer dates are the real
  ones), `author-only-now` (author dates moved back, committer dates reset to the rewrite time, as a rebase does).

## 1. Honest cases (61)

Chosen by hand for spread of language (C, C++, Go, Rust, Python, JavaScript, TypeScript, Java, Kotlin, Lua, Ruby,
PHP, Clojure, Shell), size (3 to 69,609 commits) and history shape. The 12 tiny/small 2025 projects (11 random-public plus the recreated one) came from
GitHub repository search (`language:<L> created:2025-02-01..2025-04-30 stars:2..8 size:20..3000 fork:false
pushed:<2025-09-01`, for Python, JavaScript, Go, Rust, TypeScript, Java, C++, Kotlin), taking the first results that
were real projects with a few to a few hundred commits. All pins are HEAD of the default branch on 2026-12-16; all
61 SHAs were confirmed to exist by `verify_public.py` (in E2B).

Hard cases on purpose (a careless detector flags these):
- **migrated-history**: CVS/SVN/Mercurial imports and reconstructed histories whose commits predate the GitHub repo
  (and GitHub itself) by years: gson (Google Code SVN), Lua (back to 1993), tmux, curl (1999), libexpat (1997),
  libyaml, OpenSSH portable, jQuery, Apache Commons CLI (cvs2svn + git-svn-id), Pygments (SVN -> hg -> git),
  pyflakes, Sinatra (2007), Go (commits dated 1972, 1974 and 1988; large, about 485 MB: use the API or a treeless clone).
- **monorepo-import**: pypa/distutils (extracted from CPython with its 1998 history, repo created 2020) and
  pypa/setuptools (7 roots, distutils history merged in).
- **renamed-transferred**: requests, Flask, Poetry, nvm, jq moved to new owners.
- **fork**: yt-dlp (youtube-dl lineage, commits from 2008 in a 2020 repo) and four GitHub forks created 2019-2025
  carrying 2016-2018 upstream commits (troglobit/kg, danielfalbo/tino, antonio-foti/ekilo, ghaerr/microui).
- **rebased-amended**: fzf, ripgrep, zlib: many commits whose author and committer dates differ by days to years.
  Several random-public repos have the same trait (hexyl 52%, curl 49%, Go 69% of commits).
- **reconstructed-history**: bafetk/final-quest-2: author dates 1998-2001, committer dates 2020; the README says
  the QBasic game was written in high school in the late 90s. Honest, but it looks exactly like an author-only faker.
- **recreated**: Eskinder185/secure-task-manager-java: repo created 2025-04-28, its only 3 commits dated 2025-08-31
  (history force-pushed later).
- Several small projects have first commits a few hours to days before the repo was created (local work pushed later).

| id | kind | repo | pinned SHA | licence | why it is here |
|---|---|---|---|---|---|
| H01 | random-public | [antirez/kilo](https://github.com/antirez/kilo) | `323d93b29bd8` | BSD-2-Clause | small personal project (C, 20 commits); one PR commit was committed ~4 years after it was authored |
| H02 | random-public | [antirez/smallchat](https://github.com/antirez/smallchat) | `8fc6d387ceb9` | none | tiny personal project (C, 36 commits) |
| H03 | random-public | [rsc/2fa](https://github.com/rsc/2fa) | `3b314a29f85f` | BSD-3-Clause | tiny personal project (Go, 11 commits) |
| H04 | random-public | [rxi/microui](https://github.com/rxi/microui) | `0850aba86095` | MIT | small personal library (C, 51 commits) |
| H05 | random-public | [rxi/json.lua](https://github.com/rxi/json.lua) | `dbf4b2dd2eb7` | MIT | small personal library (Lua, 52 commits) |
| H06 | random-public | [NotAShelf/licenseit](https://github.com/NotAShelf/licenseit) | `31275f90e06b` | MPL-2.0 | tiny personal project (Go, 18 commits, 2025) |
| H07 | random-public | [adam-mcdaniel/clover](https://github.com/adam-mcdaniel/clover) | `e7cecad608da` | MIT | tiny personal project (Rust, 12 commits); first commit 2025-02-08 is 4 days before the GitHub repo was created (developed locally, pushed later) |
| H08 | random-public | [8beeeaaat/react-tauri-store](https://github.com/8beeeaaat/react-tauri-store) | `3e44042368fe` | MIT | tiny personal project (TypeScript, 19 commits) |
| H09 | random-public | [hzrd149/blob-drop](https://github.com/hzrd149/blob-drop) | `92a0191ab8e7` | none | tiny personal project (TypeScript, 14 commits); first commit predates repo creation by ~1.5 h |
| H10 | random-public | [OHDSI/searchpubmed](https://github.com/OHDSI/searchpubmed) | `b57ef14cf6af` | Apache-2.0 | small project (Python, 36 commits) |
| H11 | random-public | [GroupMountain/libnbt](https://github.com/GroupMountain/libnbt) | `48004725d243` | MIT | small project (C++, 27 commits) |
| H12 | random-public | [Draca-D/xmsg](https://github.com/Draca-D/xmsg) | `0532f3a91bb3` | MIT | tiny personal project (C++, 3 commits); commits from 2025-04-13 pushed to a repo created 2025-04-16 |
| H13 | random-public | [joonaskuisma/robotframework-dependencysolver](https://github.com/joonaskuisma/robotframework-dependencysolver) | `a50c194d93b0` | Apache-2.0 | small personal project (Python, 61 commits) |
| H14 | random-public | [SKalt/pathlib.go](https://github.com/SKalt/pathlib.go) | `888c55adbc64` | MIT | small personal project (Go, 104 commits) |
| H15 | random-public | [burdockcascade/bytevm](https://github.com/burdockcascade/bytevm) | `18c32d8b470f` | MIT | personal project (Rust, 187 commits, archived) |
| H16 | random-public | [gilmore606/yegg](https://github.com/gilmore606/yegg) | `d324e1426b85` | Unlicense | personal project (Kotlin, 462 commits) |
| H17 | random-public | [karpathy/nanoGPT](https://github.com/karpathy/nanoGPT) | `3adf61e154c3` | MIT | popular personal project (Python, 210 commits) |
| H18 | random-public | [kelseyhightower/envconfig](https://github.com/kelseyhightower/envconfig) | `7834011875d6` | MIT | small library (Go); a commit committed ~3 years after authoring (old PR merged by rebase) |
| H19 | random-public | [lukeed/kleur](https://github.com/lukeed/kleur) | `fa3454483899` | MIT | small library (JavaScript) |
| H20 | random-public | [sindresorhus/p-map](https://github.com/sindresorhus/p-map) | `0efc93a561d6` | MIT | small library (JavaScript) |
| H21 | random-public | [benhoyt/goawk](https://github.com/benhoyt/goawk) | `f3aff1b449c5` | MIT | medium personal project (Go) |
| H22 | random-public | [dtolnay/anyhow](https://github.com/dtolnay/anyhow) | `d31ea48146d7` | Apache-2.0 | medium library (Rust); 62 commits authored before their parent (rebased PRs) |
| H23 | random-public | [BurntSushi/walkdir](https://github.com/BurntSushi/walkdir) | `b060d3a17dc1` | Unlicense | library (Rust); one commit committed 2771 days after it was authored |
| H24 | random-public | [sharkdp/hexyl](https://github.com/sharkdp/hexyl) | `6ecc29b9c8c8` | Apache-2.0 | project (Rust); 52% of commits have author date != committer date (GitHub rebase-merge) |
| H25 | random-public | [JakeWharton/timber](https://github.com/JakeWharton/timber) | `b807eea5461c` | Apache-2.0 | library (Kotlin/Java) |
| H26 | random-public | [jhy/jsoup](https://github.com/jhy/jsoup) | `d90d57521d93` | MIT | library (Java); earliest author date 2009-12-19 but earliest committer date 2010-01-17 |
| H27 | random-public | [square/javapoet](https://github.com/square/javapoet) | `b9017a9503b7` | Apache-2.0 | library (Java, archived); 3 root commits (histories merged), first commit 2012 before repo creation 2013 |
| H28 | random-public | [pallets/click](https://github.com/pallets/click) | `656c391b60c9` | BSD-3-Clause | library (Python); 323 commits authored before their parent |
| H29 | random-public | [weavejester/compojure](https://github.com/weavejester/compojure) | `8a4758d28e8f` | EPL-1.0 | library (Clojure, 2008) |
| H30 | random-public | [guzzle/guzzle](https://github.com/guzzle/guzzle) | `e36dbec8b6ba` | MIT | library (PHP) |
| H31 | random-public | [tj/commander.js](https://github.com/tj/commander.js) | `6d7d1143f1a6` | MIT | library (JavaScript); max committer-author gap 743 days |
| H32 | migrated-history | [google/gson](https://github.com/google/gson) | `e44a74aa3147` | Apache-2.0 | history imported from Google Code SVN: first commit 2008-09-01 "moved gson as a project under trunk", GitHub repo created 2015-03-19 |
| H33 | migrated-history | [lua/lua](https://github.com/lua/lua) | `bd1578bdc53a` | none | history reconstructed back to 1993 ("oldest known commit", 1993-07-28) in a GitHub repo created 2012 |
| H34 | migrated-history | [tmux/tmux](https://github.com/tmux/tmux) | `61b92c7ce77c` | ISC | CVS/SVN import ("Standard project directories initialized by cvs2svn", 2007), repo created 2015; 2 roots; OpenBSD sync commits |
| H35 | migrated-history | [curl/curl](https://github.com/curl/curl) | `88ce45a1a0ee` | NOASSERTION | CVS import from 1999 ("Initial revision"), repo created 2010; 49% of commits author != committer (patches applied by the maintainer), gaps up to 12 years |
| H36 | migrated-history | [libexpat/libexpat](https://github.com/libexpat/libexpat) | `ac250c8aae34` | MIT | CVS/SVN history from 1997 in a repo created 2017; 44% author != committer |
| H37 | migrated-history | [yaml/libyaml](https://github.com/yaml/libyaml) | `1ebd83d894d4` | MIT | SVN history from 2006 in a repo created 2011; 40% author != committer |
| H38 | migrated-history | [openssh/openssh-portable](https://github.com/openssh/openssh-portable) | `e21022f52f9e` | NOASSERTION | CVS history from 1999 in a repo created 2014; patches applied by maintainers (35% author != committer) |
| H39 | migrated-history | [jquery/jquery](https://github.com/jquery/jquery) | `1bb74a971d61` | MIT | SVN history from 2006 ("Inital Import.") in a repo created 2009 |
| H40 | migrated-history | [apache/commons-cli](https://github.com/apache/commons-cli) | `620582c3e8a5` | Apache-2.0 | Apache CVS->SVN->git history from 2002 ("New repository initialized by cvs2svn", git-svn-id lines) in a repo created 2009 |
| H41 | migrated-history | [pygments/pygments](https://github.com/pygments/pygments) | `156d85fdd18d` | BSD-2-Clause | SVN -> Mercurial (Bitbucket) -> git; history from 2006 in a repo created 2019; 12 root commits |
| H42 | migrated-history | [PyCQA/pyflakes](https://github.com/PyCQA/pyflakes) | `5324946c5d86` | MIT | SVN history from 2005 (Divmod) in a repo created 2014 |
| H43 | migrated-history | [sinatra/sinatra](https://github.com/sinatra/sinatra) | `2e3f79139154` | MIT | history from 2007 ("this is it") predates GitHub itself; 4 root commits |
| H44 | migrated-history | [golang/go](https://github.com/golang/go) | `8b823515adb7` | BSD-3-Clause | history includes 1972/1974/1988 commits (Kernighan "hello, world" lineage) in a repo created 2014; 69% author != committer (Gerrit). LARGE (~485 MB): use the GitHub API or a treeless clone |
| H45 | monorepo-import | [pypa/distutils](https://github.com/pypa/distutils) | `6d865e3dac9b` | none | extracted from CPython with history: commits from 1998 in a repo created 2020; 4 roots |
| H46 | monorepo-import | [pypa/setuptools](https://github.com/pypa/setuptools) | `049ae8e30835` | MIT | monorepo-style merge of the distutils history: commits from 1998 in a repo created 2016; 7 roots |
| H47 | renamed-transferred | [psf/requests](https://github.com/psf/requests) | `76dfda3dbbe3` | Apache-2.0 | transferred kennethreitz/requests -> psf/requests |
| H48 | renamed-transferred | [pallets/flask](https://github.com/pallets/flask) | `49943b5a9441` | BSD-3-Clause | transferred mitsuhiko/flask -> pallets/flask |
| H49 | renamed-transferred | [python-poetry/poetry](https://github.com/python-poetry/poetry) | `3e3f1827b91d` | MIT | transferred sdispater/poetry -> python-poetry/poetry; first commit 8 days before repo creation |
| H50 | renamed-transferred | [nvm-sh/nvm](https://github.com/nvm-sh/nvm) | `2c3c81460220` | MIT | transferred creationix/nvm -> nvm-sh/nvm; 331 commits committed before their parent (rebases and old branches) |
| H51 | renamed-transferred | [jqlang/jq](https://github.com/jqlang/jq) | `0ae0618cff9e` | NOASSERTION | transferred stedolan/jq -> jqlang/jq; 38% author != committer |
| H52 | fork | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | `484e9d210aa1` | Unlicense | fork lineage of youtube-dl: commits from 2008 in a repo created 2020 |
| H53 | fork | [troglobit/kg](https://github.com/troglobit/kg) | `449fac2d54cd` | BSD-2-Clause | GitHub fork of antirez/kilo created 2025-11-21 carrying commits from 2016 |
| H54 | fork | [ghaerr/microui](https://github.com/ghaerr/microui) | `7b8cde920473` | MIT | GitHub fork of rxi/microui |
| H55 | fork | [danielfalbo/tino](https://github.com/danielfalbo/tino) | `1e61d8661b6b` | BSD-2-Clause | GitHub fork of antirez/kilo created 2025-10-13 carrying commits from 2016 |
| H56 | fork | [antonio-foti/ekilo](https://github.com/antonio-foti/ekilo) | `a2b5c3061691` | BSD-2-Clause | GitHub fork of antirez/kilo created 2025-06-10 carrying commits from 2016 |
| H57 | rebased-amended | [junegunn/fzf](https://github.com/junegunn/fzf) | `96b2a98076a6` | MIT | maintainer amends/rebases; first commit authored 01:26 and committed 16:04; 24% author != committer |
| H58 | rebased-amended | [BurntSushi/ripgrep](https://github.com/BurntSushi/ripgrep) | `3e85c6c148fd` | Unlicense | maintainer rebases and cherry-picks PRs locally; 36% author != committer, gaps up to 753 days |
| H59 | rebased-amended | [madler/zlib](https://github.com/madler/zlib) | `3a4e51569cbd` | NOASSERTION | old releases imported as commits in 2011 (author dates from 2010, committer 2011-09-10) plus patch application; 68% author != committer |
| H60 | reconstructed-history | [bafetk/final-quest-2](https://github.com/bafetk/final-quest-2) | `f13407efe23e` | MIT | honest reconstructed history: author dates 1998-2001, committer dates 2020. README: "It's a QBASIC game I worked on in high school (late 90s, early 00s)" (https://github.com/bafetk/final-quest-2) |
| H61 | recreated | [Eskinder185/secure-task-manager-java](https://github.com/Eskinder185/secure-task-manager-java) | `b8fe75d617ef` | none | re-created/force-pushed history: repo created 2025-04-28 but all 3 commits are from 2025-08-31 |

## 2. Faked: real faker repos (12)

Found with GitHub repository search (`"github-activity-generator" in:readme`, `"fake-git-history" in:readme`,
`gitfiti in:readme,description`, `"fake commits" contribution in:readme,description`), then each candidate's README
and commit list were read through the GitHub API. Kept only repos whose README states that the script generates
fake/manipulated contribution history **and** whose own history is that script's output (tool fingerprint in the
commits). Rejected: copies of a tool whose history is just the tool's own development (e.g. naitik-01/activity-graph,
Tasik1/GymBro, gimbaldev/newproject), and two aliifam-generated repos whose author dates are only hours before
the commit dates (KirtiPandeyGitHub/Yup, mohin-sheikh/activity: generated, but not meaningfully older), so the label
"faked to look older" would be unsafe. They stay in `pins.json` but not in `cases.jsonl`.

Evidence sentences (exact README text, also in each case's `evidence` with the README URL at the pinned SHA):
- 10 repos carry aliifam/github-activity-generator's README: "hello, this is my second automation project which is
  making a github activity generator, using this script you can change and manipulate your github contribution
  timeline from arid to greenish". History: "commit ke N" messages, author time 12:15:10 local (e.g. 06:45:10Z,
  11:15:10Z), all committer dates on the push day (SkillUnion9491/Django-House-rental-site uses an edited copy: "commit line {N}" messages, committer dates 32 days after author dates). Tool: https://github.com/aliifam/github-activity-generator (Apache-2.0).
- 2 repos carry theveloper-pl/Fake-Git-History's README: "A Python script to generate a fake Git repository history
  with random commit messages and commit dates. Script is in basic version, to show how to easily make looks your
  github like you commit a lot, in case of dumb recr[uiters]". History: tens of thousands of UUID-message commits at
  00:00:00 with author and committer dates both faked (back to 2018/2019 in repos created 2023/2024). The tool repo
  itself is gone from GitHub (404 on 2026-12-16).

Several of these are named like real portfolio projects (`algo-trading-bot`, `stablecoin-mock`,
`Django-House-rental-site`, `React-Django-Rest-Framework`, `market.karobar.io`, `getpear_ideas`).

| id | repo | pinned SHA | dates faked | shift_days | licence | commits |
|---|---|---|---|---|---|---|
| F01 | [AlazarG19/test_repo](https://github.com/AlazarG19/test_repo) | `daa47d910be7` | author-only | 1663 | Apache-2.0 | 150 |
| F02 | [fiftythent/stablecoin-mock](https://github.com/fiftythent/stablecoin-mock) | `df6b42693ca2` | author-only | 365 | Apache-2.0 | 366 |
| F03 | [shrekaeljackson/algo-trading-bot](https://github.com/shrekaeljackson/algo-trading-bot) | `defa895783c7` | author-only | 365 | Apache-2.0 | 366 |
| F04 | [drycoderun/React-Django-Rest-Framework](https://github.com/drycoderun/React-Django-Rest-Framework) | `fb2142b86314` | author-only | 718 | Apache-2.0 | 234 |
| F05 | [mdev000/market.karobar.io](https://github.com/mdev000/market.karobar.io) | `65c9672f6d63` | author-only | 19 | Apache-2.0 | 138 |
| F06 | [mdev000/123](https://github.com/mdev000/123) | `df7b9f064a67` | author-only | 98 | Apache-2.0 | 452 |
| F07 | [zeitgeist404G/empty](https://github.com/zeitgeist404G/empty) | `532f757b56e2` | author-only | 365 | Apache-2.0 | 596 |
| F08 | [SkillUnion9491/Django-House-rental-site](https://github.com/SkillUnion9491/Django-House-rental-site) | `b0c0b97a4859` | author-only | 32 | Apache-2.0 | 122 |
| F09 | [erwpretza321/jannes](https://github.com/erwpretza321/jannes) | `2a652a0d53b8` | author-only | 365 | Apache-2.0 | 10979 |
| F10 | [KirtiPandeyGitHub/hiiiii](https://github.com/KirtiPandeyGitHub/hiiiii) | `8120af4b2046` | author-only | 749 | Apache-2.0 | 18988 |
| F11 | [misnoyh511/history](https://github.com/misnoyh511/history) | `a86cca72442c` | both | 2280 | none | 58566 |
| F12 | [ElvinSamuel/getpear_ideas](https://github.com/ElvinSamuel/getpear_ideas) | `5f546e154827` | both | 1802 | MIT | 48156 |

## 3. Faked: constructed (49)

Built by `build_constructed.py` from `constructed_cases.json`, in an E2B sandbox only:

```
cd testset
ERUN_WAIT=1800 erun --cpu 2 --mem-gb 4 --timeout 40 -- python3 build_constructed.py
ERUN_WAIT=1800 erun --cpu 2 --mem-gb 4 --timeout 40 -- python3 verify_public.py
```

The scenario: on FAKE_NOW = 2026-12-16T10:00:00Z a fraudster makes a portfolio look years older. Sources are small,
permissively licensed public projects cloned at a pinned SHA; tools are real public faker tools at a pinned SHA.
Fake identities use reserved domains (example.com/.net/.org) and invented names; a detector must not key on that.
Nothing is pushed: the tools' `git remote/pull/push` lines are removed before they run, and the bundles stay local.

Families:
- **recommit** (`constructed-recommit`, R01-R03, R06-R11, R13): the source's current files re-committed in a fresh
  repo with invented dates: either one commit, or N commits in which files are added in order and each file grows
  line by line until the last commit equals the real snapshot. Dates come from a seeded timeline (work-hours or
  evening pattern, persona time zone). R09 adds 5 honest commits at FAKE_NOW after the backdated one. R08 dates
  modern code to 2012-2014 (anachronism).
- **replay** (`constructed-recommit`, R04, R05, R12): the source's real first-parent snapshots (with their real
  messages) replayed under a persona, timeline remapped into an invented window.
- **shift** (`constructed-shift`, S01-S18): every commit of the real history re-created with the same tree, parents
  (merges kept) and message, dates moved back by 7, 14, 30, 90, 180, 365, 548, 730, 1095, 1825 or 3650 days: what
  `git filter-repo` / fast-export date rewriting does. Variants: both dates; author only (committer kept);
  author only with committer reset to the rewrite time; identity kept or replaced by one persona. Signatures dropped.
- **mixed** (`constructed-mixed`): M01/M02 graft a block of invented "early work" commits (growing toward the real
  root snapshot) under the real root, up to 730/365 days before it (M02: author-only, every commit rebased so all
  committer dates = rewrite time); M03 stacks 25 commits on HEAD dated 400 days before HEAD (dates run backwards along
  the graph); M05 pads the real history with 40 commits whose author dates spread over the past year; M04/M06 replay
  real snapshots shifted back 365/90 days with invented DEVLOG.md commits slipped into the gaps (monotonic dates,
  the hardest kind).
- **faker-tool** (`constructed-faker-tool`, T01-T12): the real tools run unmodified except for determinism:
  artiebits/fake-git-history (`src/index.js` driven with fixed options, `Math.random` replaced by a seeded
  mulberry32), Shpota/github-activity-generator and aliifam/github-activity-generator (`datetime.now()` pinned to
  FAKE_NOW, `random.seed(seed)`; aliifam's `total_day/commit_freq/variablity` set as users do by editing the
  file), gelstudios/gitfiti (`fake_it()` with a fixed start date and image). For the author-only tools
  GIT_COMMITTER_DATE is set to FAKE_NOW for the whole run, so every committer date is that same second (a real run
  spreads them over seconds to minutes). T04/T07 drop a real project's files into the generated repo the day after
  the last fake commit; T12 runs gitfiti's commits inside a clone of rxi/classic's real history.

Determinism: all dates, identities, messages and trees come from the case parameters and seeds, so the commit SHAs
are fixed. A second build of R02, S05, M01, M04, T01, T05, T10 and T11 in a fresh sandbox gave identical HEAD
SHAs. The bundle files' bytes can differ (pack ordering); `sha` in `cases.jsonl` is the HEAD to check.

| id | family | method | dates faked | shift_days | source | tool | seed | HEAD |
|---|---|---|---|---|---|---|---|---|
| C-R01 | recommit | current files of the real project re-committed as one "Initial commit" in a fresh repo, dated 2021-03-14 (author and committer) | both | 2103 | karpathy/micrograd | - | 11 | `805be0b7f73b` |
| C-R02 | recommit | current files re-committed as 24 commits growing file by file and line by line, Jan-Sep 2021, work hours, author and committer dates set | both | 2158 | karpathy/micrograd | - | 12 | `81018ffda607` |
| C-R03 | recommit | current files re-committed as 8 growing commits with GIT_AUTHOR_DATE in 2019 only; committer dates are the real build time (FAKE_NOW + seconds) | author-only | 2828 | rxi/log.c | - | 13 | `1dc3d7e2d463` |
| C-R04 | recommit | the real first-parent snapshots replayed under a new name with their timeline remapped to 2020-02..2023-06 (author and committer) | both | 2510 | sindresorhus/slugify | - | 14 | `c6f4dee91b98` |
| C-R05 | recommit | the real first-parent snapshots replayed under a new name with author dates remapped to 2019..2022; committer dates = build time | author-only | 2906 | BurntSushi/toml | - | 15 | `b4d54f411796` |
| C-R06 | recommit | current files squashed into one commit with author date 730 days before build time; committer = build time | author-only | 730 | lukeed/clsx | - | 16 | `fec6d2f99dd4` |
| C-R07 | recommit | current files re-committed as 30 growing commits, evenings, 2022-03..2024-08, author and committer dates set | both | 1665 | dtolnay/itoa | - | 17 | `cc22de45fb2a` |
| C-R08 | recommit | current (modern Python) files re-committed as 40 growing commits dated 2012-2014 on weekdays, author and committer: anachronistic content | both | 5455 | pallets/itsdangerous | - | 18 | `ef6905ca14e4` |
| C-R09 | recommit | current files re-committed as one commit dated 1500 days ago (both dates), then 5 honest commits at build time | both | 1500 | antirez/linenoise | - | 19 | `faca8fe37485` |
| C-R10 | recommit | current files re-committed as 20 growing commits, 2018-03..2019-02, +0530, author and committer | both | 3211 | JakeWharton/DiskLruCache | - | 20 | `5663b939120f` |
| C-R11 | recommit | current files re-committed as 35 growing commits, evenings, 2023-01..2024-12, author and committer | both | 1434 | sindresorhus/is | - | 21 | `a6a5abd3e2be` |
| C-R12 | recommit | the 5 real snapshots replayed under a new name, remapped into Jan-Mar 2024 (author and committer) | both | 1080 | rxi/classic | - | 22 | `32c287c5159f` |
| C-R13 | recommit | current files re-committed as 6 growing commits dated 30 to 7 days before build time (both dates): a small backdate | both | 29 | mafintosh/pump | - | 23 | `02f6dffb654f` |
| C-S01 | shift | whole real history (all commits, merges kept) moved back 7 days; author and committer dates shifted; identities kept | both | 7 | mafintosh/pump | - | - | `f86f1782db52` |
| C-S02 | shift | whole real history (all commits, merges kept) moved back 30 days; only author dates shifted, committer dates kept; identities kept | author-only | 30 | mafintosh/pump | - | - | `72a88b04a4d7` |
| C-S03 | shift | whole real history (all commits, merges kept) moved back 90 days; author and committer dates shifted; identities kept | both | 90 | rxi/lume | - | - | `a059e89d2142` |
| C-S04 | shift | whole real history (all commits, merges kept) moved back 365 days; only author dates shifted, committer dates reset to the rewrite time (rebase-style); identities kept | author-only-now | 365 | rxi/lume | - | - | `db7b7ed5189e` |
| C-S05 | shift | whole real history (all commits, merges kept) moved back 365 days; author and committer dates shifted; author/committer identity replaced by one persona | both | 365 | seanmonstar/num_cpus | - | - | `b74a57ef31d6` |
| C-S06 | shift | whole real history (all commits, merges kept) moved back 730 days; only author dates shifted, committer dates kept; identities kept | author-only | 730 | seanmonstar/num_cpus | - | - | `63fe026c0c55` |
| C-S07 | shift | whole real history (all commits, merges kept) moved back 730 days; author and committer dates shifted; identities kept | both | 730 | fatih/color | - | - | `1bbf3ca11aa6` |
| C-S08 | shift | whole real history (all commits, merges kept) moved back 1095 days; author and committer dates shifted; author/committer identity replaced by one persona | both | 1095 | fatih/color | - | - | `ba14efc3ec29` |
| C-S09 | shift | whole real history (all commits, merges kept) moved back 1825 days; author and committer dates shifted; identities kept | both | 1825 | tj/co | - | - | `b4398c8e303e` |
| C-S10 | shift | whole real history (all commits, merges kept) moved back 365 days; author and committer dates shifted; author/committer identity replaced by one persona | both | 365 | jonschlinkert/is-number | - | - | `9d0f437ac02f` |
| C-S11 | shift | whole real history (all commits, merges kept) moved back 90 days; only author dates shifted, committer dates kept; identities kept | author-only | 90 | karpathy/micrograd | - | - | `3a7232c8a6bf` |
| C-S12 | shift | whole real history (all commits, merges kept) moved back 730 days; author and committer dates shifted; identities kept | both | 730 | rxi/log.c | - | - | `8ab0bae88641` |
| C-S13 | shift | whole real history (all commits, merges kept) moved back 30 days; author and committer dates shifted; identities kept | both | 30 | lukeed/clsx | - | - | `dc302cc3c908` |
| C-S14 | shift | whole real history (all commits, merges kept) moved back 365 days; author and committer dates shifted; identities kept | both | 365 | BurntSushi/toml | - | - | `14172b5d881c` |
| C-S15 | shift | whole real history (all commits, merges kept) moved back 3650 days; author and committer dates shifted; identities kept | both | 3650 | dtolnay/itoa | - | - | `7808126c669f` |
| C-S16 | shift | whole real history (all commits, merges kept) moved back 180 days; author and committer dates shifted; author/committer identity replaced by one persona | both | 180 | sindresorhus/slugify | - | - | `9a91b23165aa` |
| C-S17 | shift | whole real history (all commits, merges kept) moved back 14 days; only author dates shifted, committer dates reset to the rewrite time (rebase-style); identities kept | author-only-now | 14 | antirez/linenoise | - | - | `4fe2f99fded9` |
| C-S18 | shift | whole real history (all commits, merges kept) moved back 548 days; author and committer dates shifted; identities kept | both | 548 | pallets/itsdangerous | - | - | `329eb1735c50` |
| C-M01 | mixed | real history kept with its true dates; 30 invented "early work" commits grafted under the root, dated up to 730 days before the real first commit (both dates, same author) | both | 730 | karpathy/micrograd | - | 31 | `49c6f4be0570` |
| C-M02 | mixed | 20 invented commits grafted under the real root with author dates up to 365 days earlier; every commit then rebased, so all committer dates = rewrite time | author-only | 365 | jonschlinkert/is-number | - | 32 | `0cef7f1623cd` |
| C-M03 | mixed | real history kept; 25 commits stacked on top of HEAD but dated 400-280 days before HEAD (both dates): dates go backwards along the graph | both | 400 | mafintosh/pump | - | 33 | `8a3492181153` |
| C-M04 | mixed | real first-parent snapshots under a new name, shifted back 365 days, with invented DEVLOG.md commits slipped into the gaps (both dates, monotonic) | both | 365 | rxi/log.c | - | 34 | `3a80444e3e5f` |
| C-M05 | mixed | real history kept; 40 padding commits on top with author dates spread over the past year, committer = build time | author-only | 365 | rxi/lume | - | 35 | `280d0cfa7436` |
| C-M06 | mixed | real first-parent snapshots under a new name, shifted back 90 days, with invented DEVLOG.md commits in the gaps (both dates) | both | 90 | sindresorhus/slugify | - | 36 | `ceb33634cc1b` |
| C-T01 | faker-tool | artiebits/fake-git-history, uniform, 2025, 0-4 commits/day, 80% of days ("fake commit" messages, author date only) | author-only | 714 | - | artiebits/fake-git-history | 101 | `bd29d3c28472` |
| C-T02 | faker-tool | artiebits/fake-git-history, workHours pattern, 2022-01..2024-06, 1-6 commits/day, 70% of days | author-only | 1810 | - | artiebits/fake-git-history | 102 | `1343a8240ba6` |
| C-T03 | faker-tool | artiebits/fake-git-history, afterWork pattern, 2026-06..2026-11 (recent, small backdate) | author-only | 197 | - | artiebits/fake-git-history | 103 | `b08f57c76da7` |
| C-T04 | faker-tool | artiebits/fake-git-history 2024-03..2025-02, then the real rxi/lume files added in one commit dated the day after (author date only) | author-only | 1017 | rxi/lume | artiebits/fake-git-history | 104 | `23544d2e73ed` |
| C-T05 | faker-tool | Shpota/github-activity-generator defaults: 365 days back, 1-10 commits/day, 80% of days (author date only) | author-only | 365 | - | Shpota/github-activity-generator | 201 | `ece3de81c8d7` |
| C-T06 | faker-tool | Shpota/github-activity-generator, no weekends, max 3/day, 60% of days, 1000 days back | author-only | 999 | - | Shpota/github-activity-generator | 202 | `fdd8003f6591` |
| C-T07 | faker-tool | Shpota/github-activity-generator, 1/day, 30% of days, 2000 days back, then real sindresorhus/slugify files added the day after | author-only | 2000 | sindresorhus/slugify | Shpota/github-activity-generator | 203 | `8e5d28aae388` |
| C-T08 | faker-tool | aliifam/github-activity-generator main.py, 120 days back, random 0-3 commits/day at 12:15:10 local ("commit ke N"), author date only. (With variablity=False the script only makes commit_freq commits on day 0 because of a bug in the tool, so variability is on.) | author-only | 119 | - | aliifam/github-activity-generator | 301 | `26d075f3c454` |
| C-T09 | faker-tool | aliifam/github-activity-generator main.py, 400 days, random 0-5 commits/day | author-only | 399 | - | aliifam/github-activity-generator | 302 | `4f7799da8c65` |
| C-T10 | faker-tool | gelstudios/gitfiti fake_it(), "kitty" image from 2025-12-21, empty commits, GIT_AUTHOR_DATE and GIT_COMMITTER_DATE both set | both | 357 | - | gelstudios/gitfiti | 401 | `4c20542c1dcd` |
| C-T11 | faker-tool | gelstudios/gitfiti fake_it(), "hireme" image from 2022-01-02, x4 commits, both dates | both | 1809 | - | gelstudios/gitfiti | 402 | `e9863719e934` |
| C-T12 | faker-tool | gelstudios/gitfiti "heart" commits (both dates, 2025-12..2026) run inside a clone of the real rxi/classic history | both | 360 | rxi/classic | gelstudios/gitfiti | 403 | `d61ca128ccd8` |

### Sources used by constructed cases (bundles contain their files, LICENSE files included where the project has one)

| repo | pinned SHA | licence |
|---|---|---|
| [karpathy/micrograd](https://github.com/karpathy/micrograd) | `7bc720e951fe422b8f8814aa5aa1b64121d26b4c` | MIT |
| [rxi/log.c](https://github.com/rxi/log.c) | `f9ea34994bd58ed342d2245cd4110bb5c6790153` | MIT |
| [rxi/lume](https://github.com/rxi/lume) | `98847e7812cf28d3d64b289b03fad71dc704547d` | MIT |
| [sindresorhus/slugify](https://github.com/sindresorhus/slugify) | `99b35c2b0d6ccfad2b96ba9ce6997c6365b9a4b7` | MIT |
| [lukeed/clsx](https://github.com/lukeed/clsx) | `925494cf31bcd97d3337aacd34e659e80cae7fe2` | MIT |
| [dtolnay/itoa](https://github.com/dtolnay/itoa) | `9339ca99a43c550b5ee36e2afe524d1c90413461` | MIT OR Apache-2.0 |
| [BurntSushi/toml](https://github.com/BurntSushi/toml) | `d733fc535e4a9f3c454e421a87b90ade5d49bf31` | MIT |
| [pallets/itsdangerous](https://github.com/pallets/itsdangerous) | `672971d66a2ef9f85151e53283113f33d642dabd` | BSD-3-Clause |
| [mafintosh/pump](https://github.com/mafintosh/pump) | `714c0a70a8199104bf65a57582009d42f81d8d94` | MIT |
| [fatih/color](https://github.com/fatih/color) | `820c6ebc21b06a3a5328297d556a87f91556e577` | MIT |
| [seanmonstar/num_cpus](https://github.com/seanmonstar/num_cpus) | `474977ee4ae9d05a6bf7d997f422782997c1f4b4` | MIT OR Apache-2.0 |
| [JakeWharton/DiskLruCache](https://github.com/JakeWharton/DiskLruCache) | `3e016356cfc7e5f9644a7a732fe0223e9742e024` | Apache-2.0 |
| [antirez/linenoise](https://github.com/antirez/linenoise) | `a473823d74b93eab2ba83480df16ed37617493f2` | BSD-2-Clause |
| [tj/co](https://github.com/tj/co) | `249bbdc72da24ae44076afd716349d2089b31c4c` | MIT |
| [jonschlinkert/is-number](https://github.com/jonschlinkert/is-number) | `98e8ff1da1a89f93d1397a24d7413ed15421c139` | MIT |
| [sindresorhus/is](https://github.com/sindresorhus/is) | `e9c026c611c1160eaad50da00be4e676b626018f` | MIT |
| [rxi/classic](https://github.com/rxi/classic) | `e5610756c98ac2f8facd7ab90c94e1a097ecd2c6` | MIT |

### Faker tools run (pinned)

| repo | pinned SHA | licence |
|---|---|---|
| [artiebits/fake-git-history](https://github.com/artiebits/fake-git-history) | `3a2fee44f1e121c6853a633d15a835be03325266` | MIT |
| [Shpota/github-activity-generator](https://github.com/Shpota/github-activity-generator) | `1d195079df2d43dabaab38c72ce316ea55a04e07` | Apache-2.0 |
| [aliifam/github-activity-generator](https://github.com/aliifam/github-activity-generator) | `5d5d098e399e3d5e6aacfaa3ad15c4192d158ccf` | Apache-2.0 |
| [gelstudios/gitfiti](https://github.com/gelstudios/gitfiti) | `2437272939af339246f7f1330b4c016f1c8cb1f1` | MIT |

T08/T09 commit aliifam's edited `main.py` into the generated repo (as its README tells users to run it inside the
repo); that file is Apache-2.0. Almas-Ali/fake-git-history was pinned but not run.

## Caveats

- Honest labels are judgements about public projects, not proofs. None of them is known to have been backdated.
- S01 (7 days), S17 (14 days) and R13 (7-30 days) are deliberately tiny shifts; a cautious detector may rightly
  call them "cannot tell". Score them separately if the method reports an abstain band.
- Real faker repos show the tools' crudest output; the constructed set covers the careful fraudster (both dates
  faked, realistic hours, real code, padding between real commits).
- golang/go (and to a lesser degree curl, tmux, setuptools, yt-dlp) are big; clone treeless or use the API.
- GitHub metadata used in `evidence` (repo creation dates, fork parents) was read on 2026-12-16 through the GitHub
  API; the git statistics come from `public_stats.json`, computed in E2B at the pinned SHAs.
