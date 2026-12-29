---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-KERNEL-RUNS-FIXTURE-IS-RE-RECORDED-BY-BEHAVIOUR-PRS-THAT-DO-NOT-TOUCH-THE-EXTRACTOR
phase: done
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-KERNEL-RUNS-FIXTURE-IS-RE-RECORDED-BY-BEHAVIOUR-PRS-THAT-DO-NOT-TOUCH-THE-EXTRACTOR

## Title
Short investigation: kernel_runs.jsonl moves with every behaviour change although it pins only the event extractor

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Owner decision #1093 7946991212, item E: a speed-up for the process-optimization epic, scoping only. Owner decision #1093 7951759750 (2026-12-22): INVESTIGATE only, build nothing; the chosen fix is approved separately. Owning planner: rpg-planner. Scoped 2026-12-22 by agent-working-planner-u24.

## Scope
Investigate, then propose one change so that a behaviour PR no longer re-records the fixture. Options to compare: (1) feed the extractor recorded inputs instead of a live kernel run; (2) replace the two live runs with small hand-built states that cover the same events; (3) compare against the merge base in the same run instead of a committed file; (4) drop the live runs if the unit corpus already covers what they catch.

## Out of Scope
Changing the extractor. Re-recording the fixture. Building the chosen option (a follow-up ticket).

## Acceptance Criteria
1. For each option: what it still catches, what it stops catching, its size on disk and its run time.
2. A list of event kinds that only the kernel runs cover today, not the unit corpus.
3. One recommendation, with the review of the testing and rpg planners.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261028-EVENT-EXTRACTOR-CHARACTERIZATION-TESTS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tests/unit/observability/extractor_characterization/, tests/fixtures/event_extractor_characterization/kernel_runs.jsonl

## Assumptions / Open Questions
The file is a test fixture, so its owning planner dispatches. Recorded inputs may be large and may break when a state class changes: check this first for option 1.

## Durable state, lifecycle and clocks
None: a committed test fixture.

## Problem
The fixture (400 rows, 188 KB) holds digests of what the extractor emits over two live 200-tick runs, so any change of the simulation moves it. Counted on main 5558e3d30 by file path: 22 commits re-recorded it after it was created, and 19 of them changed no event-extractor file. Each re-record adds a row diff (2 to 328 rows) that no reviewer can read, and two open behaviour PRs conflict on it.

## Approach
Compare the options on the current fixture; no build.

## Revert Path
Nothing to revert: a report.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
SUPERSEDED

## Disposition Rationale
Done another way: #1240 (commit 1611d593f) replaced the recorded kernel_runs.jsonl with live checks.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261222-KERNEL-RUNS-FIXTURE-IS-RE-RECORDED-BY-BEHAVIOUR-PRS-THAT-DO-NOT-TOUCH-THE-EXTRACTOR: close, done
```
