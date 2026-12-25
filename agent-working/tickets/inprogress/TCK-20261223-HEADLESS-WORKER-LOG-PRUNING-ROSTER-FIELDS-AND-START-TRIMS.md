---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS
phase: open
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS

## Title
Headless workers, the parts left out of the second PR: prune old run logs, roster fields for disposable roles, a shorter start for workers

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P3

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
Split on 2026-12-23 from TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS, which kept only its first items. No new scope: owner approval #1093 7865194672 (D4) and 7881373782.

## Scope
1. Remove the log folders of closed runs older than a set age; the run record stays, and each removal is logged with its size.
2. Roster fields `lifetime` and `phases` for a role that may run as a disposable worker, and the `max_sessions` check that goes with them.
3. A worker's SessionStart prints only what a one-step worker needs.
4. `wait --through-quiet`: keep waiting on a worker that is quiet but still running.
5. Worker rule on refused commands, made clearer (owner #1093 8062177695): a refused command may be repeated only in a form these rules already name; anything else is reported as `blocked`.
6. The start pack finds plan.md and test_plan.md in `stored_artifacts/`, where plans now live, and in `staging_artifacts/` for older tickets.

## Out of Scope
Flipping any role's `lifetime` or retiring a seat (TCK-20261219-SEAT-COMMS-GO-LIVE); .claude/settings.json; raising a worker limit; RPG or testing workers (each needs its own owner ask).

## Acceptance Criteria
1. Pruning never touches an open run, a run younger than the age, or the run record; one test each.
2. The roster validator rejects an unknown `lifetime` or phase.
3. A worker's SessionStart text is measured before and after, in tokens; an interactive seat's text is unchanged.
4. `wait --through-quiet` returns only when the run has ended.
5. The rule text in the pack says what scope item 5 says; one test.
6. A pack built with the plan in either folder holds it; with both, the stored one is used; one test.

## Related Tickets
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE, TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS.

## Related Docs
docs/guides/cross_session_messages.md (Headless workers)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/headless_*.py, tools/sessions/roster.py, tools/sessions/session_start_hook.py, registries/session_roles.yaml, tests/tools/

## Assumptions / Open Questions
- Not needed to close the epic (finish plan 2026-12-23); start it when real runs show which part is worth building.
- Pruning is a delete of run data: name the age and the paths in plan.md and get the planner's approval before the first real run.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Run logs grow without a limit, the roster cannot say that a role is disposable, and a worker pays for start text written for a long-lived seat.

## Approach
Four small additions to the existing headless commands.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
