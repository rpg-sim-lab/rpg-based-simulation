---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-180K-COMPACTION-TRIAL-ENDS
phase: done
date: 2026-12-29
tags: [process-improvement, agent-monitoring]
---

# TCK-20261229-THE-180K-COMPACTION-TRIAL-ENDS

## Title
The trial of compaction at about 180k ends: rpg-planner and lead-planner-u24 get the normal window again

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 7; src 0; layers 0

## Request Summary
Owner, #1093 8174020923: the 180k compaction trial ends, the seat list is emptied, then both seats are relaunched with the 283k window.

## Scope
Empty `SMALL_WINDOW_SEATS`; tests and the three docs that describe the trial follow.

## Out of Scope
The relaunch of the two seats (lead-planner-u24). Removing the smaller window from the tool.

## Acceptance Criteria
1. The launcher gives all twenty-one window seats 283,000.
2. Both former trial seats get the note, carry-on and reset lines at 225k, 250k and 275k.
3. The smaller window still works for a seat put on the list, so a later trial needs one line.

## Related Tickets
TCK-20261228-TWO-SEATS-TRY-COMPACTION-AT-ABOUT-180K-FOR-ONE-DAY

## Related Docs
docs/guides/agent_session_reset_boundaries.md ("Over 250k context"), docs/agent-monitoring/README.md, docs/agent-monitoring/schema.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/context_size.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
In the trial the more frequent compactions cost more than the smaller context saved: rpg-planner cost more per turn than the day before, and lead-planner-u24 about the same. The workloads of the two days were not equal.

## Approach
Empty the seat list. The mechanism stays, tested with the two seats put back on the list.

## Revert Path
Revert the commit and relaunch the two seats.

## Implementation Notes
A seat still running with the smaller window after this lands in its tree gets no note line before its compaction, because the note line is back at 225k. The relaunch ends that.

## Test Summary
`tests/tools/test_context_pilot.py`, `tests/tools/test_session_launch.py` and `tests/tools/test_context_size.py`: 174 passed (light run).

## Files Changed
- `tools/sessions/context_size.py`
- `tests/tools/test_context_pilot.py`, `tests/tools/test_session_launch.py`
- `docs/guides/agent_session_reset_boundaries.md`, `docs/agent-monitoring/README.md`, `docs/agent-monitoring/schema.md`

## Completion Summary
No seat is on the smaller-window list. From their next launch rpg-planner and lead-planner-u24 compact at about 250k like the other window seats.
