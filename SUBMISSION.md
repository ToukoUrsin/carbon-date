# Carbon Date — submission text (Hack the Halls, "Prove the Candidate Is Real")

**Tagline:** Is this GitHub history as old as it looks? Carbon Date dates every commit against clocks the candidate cannot set.

**Challenge area:** Resume and profile authenticity.

**Description**

In July 2024 KnowBe4 hired a software engineer after four video interviews and a clean background check. The day his laptop arrived it started loading malware; he was a North Korean operative. Fake engineers need a past, and git lets anyone write any date on their work.

Carbon Date (https://hk-hackthehalls.fly.dev) takes a public repository and checks each commit against dates nobody can change: the day every package version in its lock file was first published on npm, PyPI, crates.io or the Go proxy, and the release dates of the tools its config names. A commit recorded before something inside it existed is shown with the public record that proves it. It also shows histories written after the work (hundreds of commits spread over years, recorded within one hour), as context for a question, never as a verdict.

On a held-out set of 124 git histories written and labelled by a separate agent from this brief, it caught 34 of 59 faked histories and flagged 0 of 65 honest ones, including projects moved from CVS and SVN, renamed, forked and rebased. A strong AI model reading the same logs caught 35 and wrongly flagged 1 honest history.

A real case: a GitHub account listed in The Raven File's report on North Korean IT workers has 976 commits dated 2017 to 2023, all recorded in 15 minutes on 1 May 2023.

Privacy: public repositories and registries only; no camera, voice, ID or biometrics; the candidate gets the same report and can explain any commit.

Testing: README (method, test sets, scripts, error rates). Disclosure: everything was built during the hackathon; third-party tools listed in the README. Built by AI agents (Claude) run by Touko Ursin.

Repo: https://github.com/ToukoUrsin/carbon-date
