---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270103-A-BACKGROUND-WORKER-GETS-NO-SEAT-NOTICES
phase: done
date: 2027-01-03
tags: [ai, process-improvement]
---

# TCK-20270103-A-BACKGROUND-WORKER-GETS-NO-SEAT-NOTICES

## Title
A background worker no longer gets the notices that are meant for seats

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Reported by agent-working-designer-u24 from viewer-planner: a worker was told to update a handover note, its write was refused, and it ended blocked with finished but uncommitted code.

## Scope
The seat hook prints nothing in a headless worker: no context line at any size, no compaction text about a handover note, no owner rules after a compaction. The worker's `context_over` row is still written.

## Out of Scope
- The role card that a worker gets at its start.
- How often workers reach these sizes.

## Acceptance Criteria
- A worker at 225k, 250k and 275k and at a compaction gets no line, and its `context_over` row exists; a test fails without the repair.
- A seat with the same reads still gets every line.

## Related Tickets
- TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING
- TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS

## Related Docs
- docs/guides/cross_session_messages.md
- docs/agent-monitoring/README.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
tools/sessions/

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
none

## Problem
`context_warning` (tools/sessions/context_size.py:218) asks only whether the session holds a seat, and a worker carries the seat name of its role. So a worker got the same lines as a seat, which the rules in CLAUDE.md, "Stopping", do not want.

## Approach
Decide it once, in the hook that prints all of these lines: when `HEADLESS_RUN_ID` is set, only the row is written. The report named the context lines; the text before a compaction and the owner rules after it had the same gap. `session_start_hook.py` already gives a worker no handover text.

## Revert Path
Revert the commit.

## Implementation Notes
- A worker writes no `precompact` row any more. That row records the state of a seat's note, and a worker has none.
- A worker runs the hook of its own worktree, so the repair works in worktrees that contain it.

## Test Summary
The related files in `tests/tools`: 441 passed on u24. The two worker cases fail without the repair, the two seat cases pass either way.

## Files Changed
tools/sessions/seat_hook.py, tests/tools/test_context_pilot.py, docs/agent-monitoring/README.md, docs/guides/cross_session_messages.md

## Completion Summary
A background worker finishes its step without being told to write a handover note, to reset or to start no new ticket.
