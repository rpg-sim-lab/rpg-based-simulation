---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261225-SIMQ-NIGHTLY-STARTS-AFTER-THE-DAYS-MERGES
phase: done
date: 2026-12-25
tags: [simulation-quality]
---

# TCK-20261225-SIMQ-NIGHTLY-STARTS-AFTER-THE-DAYS-MERGES

## Title
The SimQ nightly starts in the evening, after most of the day's merges

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 2; src 0; layers 1

## Request Summary
Raised by lead-planner-u24 on 2026-12-25. The schedule of 06:37Z started at 14:17Z on 2026-12-24; 12 later merges that touch src/, data/ or config/ stayed unmeasured that day.

## Scope
Move the schedule to 17:37Z and correct the audit guide.

## Out of Scope
The daily batch and slow-regression schedules.

## Acceptance Criteria
1. The workflow's cron is 17:37Z, clear of the other schedules.
2. docs/simulation_quality/audit_workflow.md gives the same time.

## Related Tickets
- TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE

## Related Docs
docs/simulation_quality/audit_workflow.md

## Related Stored Artifacts
None.

## Related Code Areas
.github/workflows/simq-nightly.yml

## Assumptions / Open Questions
GitHub starts schedules several hours late, not guaranteed; the first evening runs show the real hour.

## Durable state, lifecycle and clocks
None.

## Problem
The nightly measures main before most of the day's merges land.

## Approach
One cron line. The daily batch at 17:17Z already uses this window.

## Revert Path
Revert the PR; the old time returns.

## Implementation Notes
The schedule moved from 06:37Z to 17:37Z; the comment and the audit guide say so. Owner informed (#1093 8052302838).

## Test Summary
The workflow file parses and shows the new cron. No test names the time (searched). The real start hour shows in the first evening run.

## Files Changed
.github/workflows/simq-nightly.yml; docs/simulation_quality/audit_workflow.md

## Completion Summary
The SimQ nightly is scheduled for the evening, after most of the day's merges.
