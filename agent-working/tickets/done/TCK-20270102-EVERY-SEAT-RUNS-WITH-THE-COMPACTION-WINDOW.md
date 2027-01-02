---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-EVERY-SEAT-RUNS-WITH-THE-COMPACTION-WINDOW
phase: done
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# TCK-20270102-EVERY-SEAT-RUNS-WITH-THE-COMPACTION-WINDOW

## Title
Every seat runs with the compaction window

## Status
DONE

## Tier
hotfix

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 12; src 0; layers 1

## Request Summary
The owner made the 283k compaction window the default for every seat (rpg-private#2 8302005420).

## Scope
1. The launcher gives every seat the window; the fixed list of seat names is removed.
2. The context lines and both note checks at a compaction apply to every session that holds a seat.
3. Rule row #1093 7982978801 and the three docs say so.

## Out of Scope
Restarting running seats; background workers, which are launched without the window; the unused smaller window.

## Acceptance Criteria
- Every role and numbered instance of the roster is launched with the window, and a new role needs no entry of its own.
- A session without a seat is told nothing new.

## Related Tickets
- TCK-20270102-NEW-SEATS-GET-THE-COMPACTION-WINDOW
- TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/README.md
- docs/agent-monitoring/schema.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
tools/sessions/context_size.py, tools/sessions/launch.py, tools/sessions/seat_notes.py, tools/sessions/session_start_hook.py

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
none

## Problem
The window depended on a hand-kept list of 25 seat names. Sixteen roles were not on it, and a new role could be forgotten.

## Approach
Holding a seat is the condition. The lighter check after a compaction, which served only seats outside the list, is removed with its tests.

## Revert Path
Revert the commit; running seats keep their window until their next restart.

## Implementation Notes
A seat still running without the window is told "compaction or reset follows" at 225k and to reset at 250k, as before.

## Test Summary
- Launch, context, compaction, seat and docs suites pass. Seven tests that expected seats outside the list were changed to the new default.

## Files Changed
tools/sessions (4 files), tests/tools (4 files), docs (3 files), agent-working/lead/rules_in_force.md

## Completion Summary
Every seat is launched with the 283k window and there is no list to keep.
