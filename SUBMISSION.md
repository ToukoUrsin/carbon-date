# Carbon Date — submission text (Hack the Halls, "Prove the Candidate Is Real")

**Tagline:** Is this GitHub history as old as it looks? Check a candidate's repositories against dates nobody can change.

**Challenge area:** Resume and profile authenticity.

**Description**

In July 2024 KnowBe4 hired a software engineer after four video interviews and a clean background check. The day his laptop arrived it started loading malware: he was a North Korean operative. Fake engineers need a past, and git lets anyone write any date.

Carbon Date (https://hk-hackthehalls.fly.dev) reads a candidate's public GitHub repositories and gives two kinds of evidence, each with its source:
- Proof: commits recorded before something inside them existed, such as a package or tool version first published later (npm, PyPI, crates.io, Go, Node.js).
- Questions: years of commits recorded in one sitting, typed timestamps, generator messages. Honest rebuilds can look like this, so the report asks the candidate.

Generated graphs: on 58 real repositories labelled by a separate agent, it caught 13 of 15 fakes and flagged 0 of 43 honest developers. An AI model reading the git logs caught more (15) and flagged 1.

Careful fakes, both dates moved: of 30 real portfolios re-dated 3-5 years, Carbon Date caught 30, the AI 4. Of the 30 originals it proved 0 fake and asked about 2 (their owners had rewritten their histories).

In the wild: of 7,583 repositories created on GitHub since March 2025, 50 had commits dated over a year before the repository existed. Carbon Date proved one backdated: a portfolio created in July 2026 whose 224 commits carry dates four years earlier and run Node.js 20, released in 2023. We do not name it.

A real case: an account listed in The Raven File's report on North Korean IT workers has 976 commits dated 2017 to 2023, all recorded in 15 minutes.

Privacy: public repositories and registries only; no AI model, camera, voice, ID or biometrics; reports deleted after 30 days; the candidate sees the same report and can answer about any commit.

Testing, error rates and tools: README. Built during the hackathon by AI agents (Claude) run by Touko Ursin.

Repo: https://github.com/ToukoUrsin/carbon-date
