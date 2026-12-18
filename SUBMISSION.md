# Carbon Date — submission text (Hack the Halls, "Prove the Candidate Is Real")

**Tagline:** Is this GitHub history as old as it looks? Check a candidate's repositories against dates nobody can change.

**Challenge area:** Resume and profile authenticity.

**Description**

In July 2024 KnowBe4 hired a software engineer after four video interviews and a clean background check. The day his laptop arrived it started loading malware: he was a North Korean operative. Fake engineers need a past, and git lets anyone write any date.

Carbon Date (https://hk-hackthehalls.fly.dev) reads a candidate's public GitHub repositories and gives two kinds of evidence, each with its source:
- Proof: a commit recorded before something inside it existed, such as a package version first published later (npm, PyPI, crates.io, Go).
- Questions: years of commits recorded in one sitting, typed timestamps, generator messages. Honest rebuilds can look like this, so the report asks the candidate.

Generated graphs: on a held-out set of 58 real public repositories chosen and labelled by a separate agent, it caught 13 of 15 fakes and flagged 0 of 43 honest developers (portfolios, SVN imports, forks, archives). A strong AI model reading the same git logs caught more fakes (15) and flagged 1 honest developer.

Careful fakes: 30 real portfolio projects re-dated 3-5 years older with ordinary-looking dates. Carbon Date caught 30 of 30, each with a public receipt; the AI model reading the log caught 4. It called 0 of the 30 real projects proven and asked about 2: their owners had rewritten their histories, and one or two commits really do contain packages published later.

Carbon Date uses no AI model, and every finding has a reason anyone can check.

A real case: a GitHub account listed in The Raven File's report on North Korean IT workers has 976 commits dated 2017 to 2023, all recorded in 15 minutes on 1 May 2023.

Privacy: public repositories and registries only; no camera, voice, ID or biometrics; reports are deleted after 30 days; the candidate gets the same report and can answer about any commit.

Testing, error rates and tools: README. Built during the hackathon by AI agents (Claude) run by Touko Ursin.

Repo: https://github.com/ToukoUrsin/carbon-date
