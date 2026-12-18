# Carbon Date — submission text (Hack the Halls, "Prove the Candidate Is Real")

**Tagline:** Is this GitHub history as old as it looks? Check a candidate's repositories against dates nobody can change.

**Challenge area:** Resume and profile authenticity.

**Description**

In July 2024 KnowBe4 hired a software engineer after four video interviews and a clean background check. The day his laptop arrived it started loading malware: he was a North Korean operative. Fake engineers need a past, and git lets anyone write any date.

Carbon Date (https://hk-hackthehalls.fly.dev) reads a candidate's public GitHub repositories and gives two kinds of evidence, each with its source:
- Proof: a commit recorded before something inside it existed, such as a package version first published later (npm, PyPI, crates.io, Go).
- Questions: years of commits recorded in one sitting, typed timestamps, generator messages. Honest rebuilds can look like this, so the report asks the candidate.

Generated graphs: on a held-out set of {{HOLDOUT_CASES}} real public repositories chosen and labelled by a separate agent, it caught {{CAUGHT}} of {{FAKED}} fakes and flagged {{FF}} of {{HONEST}} honest developers (portfolios, SVN imports, forks, archives). A strong AI model reading the same git logs caught more fakes ({{LLM_CAUGHT}}) and flagged {{LLM_FF}} honest developer.

Careful fakes: 30 real portfolio projects re-dated 3-5 years older with ordinary-looking dates. Carbon Date caught {{S4_CAUGHT}} of {{S4_N}}, each with a public receipt; the AI model reading the log caught {{S4_LLM}}. It called {{S4_RED}} of the {{S4_HON}} real projects proven and asked about {{S4_FF}}: their owners had rewritten their histories, and one or two commits really do contain packages published later.

Carbon Date uses no AI model, and every finding has a reason anyone can check.

A real case: a GitHub account listed in The Raven File's report on North Korean IT workers has {{PERS_N}} commits dated {{PERS_FROM}} to {{PERS_TO}}, all recorded in {{PERS_MIN}} minutes on 1 May 2023.

Privacy: public repositories and registries only; no camera, voice, ID or biometrics; reports are deleted after 30 days; the candidate gets the same report and can answer about any commit.

Testing, error rates and tools: README. Built during the hackathon by AI agents (Claude) run by Touko Ursin.

Repo: https://github.com/ToukoUrsin/carbon-date
