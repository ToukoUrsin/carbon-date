# PRODUCT.md — Carbon Date

(Written without a user interview: the entry runs autonomously and the owner may not be asked. Everything here is inferred from the hackathon brief and the measured spikes; assumptions are labelled.)

## What it is
Carbon Date dates a developer's git history against clocks the developer cannot set: the public publish time of every package version a commit pins (npm, PyPI, crates.io, Go proxy) and the release date of every toolchain version its config names. A commit that was recorded before something inside it existed is shown with its receipt. It never says "fake" about a person.

## Who uses it
- Primary: one of five people on a small remote startup's hiring team, the evening before a technical interview, looking at a candidate's GitHub (assumption: no security team, no budget, reads on a laptop, sometimes a phone).
- Secondary: the candidate, who receives the same report and can answer any finding.
- Judges of DevSpot's "Hack the Halls" (developers, the organiser) who open the link once.

## The job
"Is this GitHub history as old as it looks?" Paste a repo, get a calm answer in under a minute: consistent / nothing to date / some commits were recorded before their contents existed, with receipts anyone can check on npm or PyPI.

## Principles
- Evidence, not verdicts. Every red item links to the public record that proves it.
- Restraint protects honest candidates: rebases, imports and wrong clocks are named as honest causes; "nothing to date" is never suspicious.
- Public data only; nothing biometric; nothing stored about the person beyond the repo URL and commit hashes.
- Plain words. No jargon a recruiter would not know (no "floor", "SHA", "lockfile" in headlines; explain once).

## Tone
Quiet, exact, forensic but kind. Like a good lab report, not a fraud alarm.
