# Carbon Date — submission text (Hack the Halls, "Prove the Candidate Is Real")

**Tagline:** Is this GitHub history as old as it looks? Check a candidate's repositories against dates nobody can change.

**Challenge area:** Resume and profile authenticity.

**Description**

In July 2024 KnowBe4 hired a software engineer after four video interviews and a clean background check. The day his laptop arrived it started loading malware: he was a North Korean operative. Fake engineers need a past, and git lets anyone write any date.

Carbon Date (https://hk-hackthehalls.fly.dev) reads a candidate's public GitHub repositories and gives two kinds of evidence, each with its source:
- Proof: commits recorded before something inside them existed, such as a package or tool version first published later (npm, PyPI, crates.io, Go, Node.js).
- Questions: years of commits recorded in one sitting, typed timestamps, generator messages. Honest rebuilds can look like this, so the report asks the candidate.

Generated graphs: on {{HOLDOUT_CASES}} real repositories chosen and labelled by a separate AI agent, it raised a question on {{CAUGHT}} of {{FAKED}} fakes (none as proof) and flagged {{FF}} of {{HONEST}} honest histories. An AI model reading the same git logs (it was not given lock files or registry dates) caught more ({{LLM_CAUGHT}}) and flagged {{LLM_FF}}.

Careful fakes, both dates moved: of 30 real portfolios re-dated 3-5 years to our recipe (lock files kept; the red threshold was set after this set), Carbon Date caught {{S4_CAUGHT}}, the AI {{S4_LLM}}. Of the 30 originals it proved {{S4_RED}} fake and asked about {{S4_FF}} (their owners had rewritten their histories).

A real case: an account listed in The Raven File's report on North Korean IT workers has {{PERS_N}} commits dated {{PERS_FROM}} to {{PERS_TO}}, all recorded in {{PERS_MIN}} minutes.

Privacy: public repositories and registries only; no AI model, camera, voice, ID or biometrics; reports deleted after 30 days; the candidate sees exactly the report the team sees, so they can explain it.

Testing, error rates and tools: README. Built during the hackathon by AI agents (Claude) run by Touko Ursin.

Repo: https://github.com/ToukoUrsin/carbon-date

Video: https://youtu.be/b4wIVE6_P4c
