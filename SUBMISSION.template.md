# Carbon Date — submission text (Hack the Halls, "Prove the Candidate Is Real")

**Tagline:** Is this GitHub history as old as it looks? Check a candidate's repositories against dates nobody can change.

**Challenge area:** Resume and profile authenticity.

**Description**

In July 2024 KnowBe4 hired a software engineer after four video interviews and a clean background check. The day his laptop arrived it started loading malware; he was a North Korean operative. Fake engineers need a past, and git lets anyone write any date on their work.

Carbon Date (https://hk-hackthehalls.fly.dev) reads a candidate's public GitHub repositories and gives two kinds of evidence, each with its source:
- Questions: hundreds of commits spread over years but recorded in one sitting, timestamps typed by a script, messages from contribution-graph generators. These catch most fakes. Honest imports and rebuilds can look like this, so the report asks the candidate instead of judging.
- Proof: a commit recorded before something inside it existed: a package version first published later (npm with its file hash checked, PyPI, crates.io, Go proxy), a tool version not yet released. Rarer, but final, and it catches the careful faker whose git log looks normal.

On a held-out set of {{HOLDOUT_CASES}} real public repositories chosen and labelled by a separate agent from this brief, it caught {{CAUGHT}} of {{FAKED}} faked histories and wrongly flagged {{FF}} of {{HONEST}} honest developers, including junior portfolios, histories imported from SVN and Bitbucket, cherry-picked forks and restored archives. A strong AI model reading the same git logs caught {{LLM_CAUGHT}} and wrongly flagged {{LLM_FF}}. Carbon Date sends nobody's data to a model, and every finding has a reason anyone can check. Larger test sets with constructed fakes are in the repository.

A real case: a GitHub account listed in The Raven File's report on North Korean IT workers has {{PERS_N}} commits dated {{PERS_FROM}} to {{PERS_TO}}, all recorded in {{PERS_MIN}} minutes on 1 May 2023.

Privacy: public repositories and registries only; no camera, voice, ID or biometrics; the candidate gets the same report and can explain any commit.

Testing: README (method, test sets, scripts, error rates). Disclosure: everything was built during the hackathon; third-party tools listed in the README. Built by AI agents (Claude) run by Touko Ursin.

Repo: https://github.com/ToukoUrsin/carbon-date
