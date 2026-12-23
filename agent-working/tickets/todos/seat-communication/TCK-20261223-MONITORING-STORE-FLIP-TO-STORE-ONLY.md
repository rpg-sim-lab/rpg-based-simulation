---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY
phase: open
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY

## Title
R7 last step: hook-written monitoring rows go only to the host store

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Last step of R7 (owner #1093 7884291197, retirement contract). TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD builds the export, the readers and the week close with `MODE` still `both`; this ticket sets `MODE = "store"`. Split 2026-12-23 by agent-working-planner-u24, because the seven-day comparison and the owner's answer on delete protection cannot exist before 2026-12-29 and the code can merge earlier.

## Scope
Set `MODE = "store"` in `tools/agent-monitoring/monitoring_store.py` and change the tests that pin the mode. Record the comparison result of both hosts.

## Out of Scope
Pruning the store. CLAUDE.md wording (TCK-20261220-CLAUDE-MD-RETIRE-WORDING). `src/` readers.

## Acceptance Criteria
1. Seven days of parallel run on u24 (from 2026-12-22T14:57:00Z) and on Ubuntu (from 2026-12-22T15:04:31Z), compare output recorded per host. Every `git_only` batch is mapped to its worktree and the time that worktree first had 8858107a3; no difference stays unexplained.
2. Each moved kind has at least one row in the store from a real session, or the record names the kind as unproven. `precompact` had none on 2026-12-23: testing-planner's rows (last 06:08Z) predate its merge of the store code (07:01Z).
3. The owner has decided the delete protection for the store path, and it is in place, before the flip.
4. A clone that does not outlive its session (a cloud session) still writes git shards after the flip, shown by a test.
5. After the flip, on each host: one real session's rows are in `only/`, none of the moved kinds is new in git, and the next week close exports them.

## Related Tickets
TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD (first), TCK-20261220-MONITORING-ROWS-OUT-OF-GIT, TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
The plan of TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD.

## Related Code Areas
tools/agent-monitoring/monitoring_store.py, tests/tools/

## Assumptions / Open Questions
Owner item, open: `rm` in the store path runs without a question today. Asked with the CLAUDE.md and settings diff about 2026-12-29.
Open until agent-working-planner answers: who runs the week close on Ubuntu after the flip.

## Durable state, lifecycle and clocks
Rows live in the host store per week and kind; exported to git at the week close; not pruned here.

## Problem
Every session still commits hook-written rows in per-branch shards, and rows on unmerged branches are stranded.

## Approach
Flip one flag once the comparison is clean and the owner has answered.

## Revert Path
Set `MODE` back to `both`, run the export for all weeks, commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
