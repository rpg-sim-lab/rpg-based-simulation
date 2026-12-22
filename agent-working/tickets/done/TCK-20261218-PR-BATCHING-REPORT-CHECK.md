---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-PR-BATCHING-REPORT-CHECK
phase: done
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-PR-BATCHING-REPORT-CHECK

## Title
The post-close check reports a standalone no-code PR that should have ridden its track's next PR

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Lead finding of 12-18, which the owner OK'd as a speed-up under #1093 7836193209 (item 3 of the lead's CI list). The ride-along rule (#715 6793205403, delivery_process.md "PR Lifecycle") says no-code changes ride their track's next PR. Today #1161 (ticket filings) and #1165 (a tests hotfix) went out alone. The check is report-only first and never blocks.

## Scope
- A new report line in `tools/gate_checks/post_close_check.py` (the `close-check` job). When the PR changes no game code (the item 6 list: `src/`, `frontend/`, `data/`, `docs/mechanics`, `docs/engine`, `docs/parity_ledger`, `docs/world_rules`), it reports:
  - the PR's track;
  - how many other standalone no-code PRs on that track merged in the last 24 h (`gh` API, read-only);
  - `flag` when that count is 1 or more.
  The line is `NA` when the PR changes game code, `unknown (<reason>)` when the API read fails, and `pass` otherwise.
- Track = the owning domain of the branch's closing tickets' files (`tools/sessions/route.py`). If that is ambiguous, use the branch-name prefix. The investigation picks one rule and records why.
- The "unblocks a waiting seat" exception: the PR body's Review notes may carry `Standalone: <reason>`. The line then reads `pass (standalone: <reason>)`.
- One sentence in delivery_process.md "PR Lifecycle", next to the ride-along rule: the check exists, is report-only, and the `Standalone:` line is the escape.

## Out of Scope
- Blocking. Whether this ever blocks is a later owner call.
- The CI path filter and draft skip (TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS).

## Acceptance Criteria
1. Fixture tests: a no-code PR with an earlier standalone no-code PR on the same track in the last 24 h gives `flag`; with none, `pass`; a game-code PR gives `NA`; an API failure gives `unknown`, never `pass`; `Standalone: x` gives `pass (standalone: x)`.
2. A replay over the last 7 days of merged PRs (read-only) lists which PRs would have been flagged, and includes #1161 and #1165, or explains why not.
3. The close-check job never goes red on a finding.

## Related Tickets
TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB (the job this extends).

## Related Docs
docs/guides/delivery_process.md ("PR Lifecycle", "The post-close check on every PR").

## Related Stored Artifacts
None yet.

## Related Code Areas
tools/gate_checks/post_close_check.py, tools/sessions/route.py, tests/tools/test_post_close_check.py.

## Assumptions / Open Questions
- The track rule (domain or branch prefix) is decided at plan stage, and the plan goes to the lead.

## Durable state, lifecycle and clocks
None. This is a report line computed per CI run; nothing is stored.

## Problem
No-code PRs go out alone when they should ride, and each costs a full CI run plus a merge.

## Approach
One report-only line in the existing post-close check.

## Revert Path
Revert the commit, which removes the line.

## Implementation Notes
- Plan steps 1-7 as written, with the lead's Q1 option (a) (count no-code merges in the last 24 h). `batching_line` sits after `od12_line`; failures are wrapped by `batching_report_line` so no other line changes.
- Track: branch prefix (longest domain name or the `aw` alias), else the one domain `route.py` reports as owner of every changed file, else `unknown (track)`.
- To keep `batching_line` under the complexity limit the other-PR scan is `_recent_no_code`.
- delivery_process.md: the existing report-only sentence now says what the check does, and the post-close-check list has a batching bullet.
- AC2: `replay.md` and `replay.py` in the stored artifacts dir. #1161 is flagged (prior no-code rpg PR #1164) and #1165 is flagged (prior no-code testing PR #1160).
- Branch aw-monitoring-week-close, on top of the W51 close.

## Test Summary
`pytest tests/tools/test_post_close_check.py tests/tools/test_session_route.py -m "not slow" -q`: 147 passed (9 new batching tests cover T1-T9; T3 and T7 are parametrised). ruff on tools/gate_checks/post_close_check.py: clean.

## Files Changed
tools/gate_checks/post_close_check.py, tests/tools/test_post_close_check.py, docs/guides/delivery_process.md, the stored artifacts for this ticket, and the monitoring rows.

## Completion Summary
The close-check report now has a report-only `batching (ride-along)` line. It never blocks, and a failed read is `unknown`.
