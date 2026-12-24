---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPACTION-WINDOW-FOR-RPG-DESIGNER
phase: done
date: 2026-12-24
tags: [process-improvement, agent-monitoring]
---

# TCK-20261224-COMPACTION-WINDOW-FOR-RPG-DESIGNER

## Title
The u24 rpg-designer seat gets the compaction window

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Owner decision #1093 8028960831 (2026-12-24): auto-compact is extended to `rpg-designer` on u24, on the same terms as the other seats (7982978801). It widens 8025884441 and 8027212283, which had left this seat out. `lead-planner-u24` and the u24 agent-working seats keep the manual /clear.

## Scope
1. `tools/sessions/context_size.py`: add `rpg-designer` to `COMPACTION_PILOT_SEATS` and the decision's id to its comment.
2. `tests/tools/test_session_launch.py`: the test that lists the exact names, now twelve; its name and docstring too.
3. `tests/tools/test_context_pilot.py`: add the seat to the two tests that bind a real seat (note line once at 225k, hook process). `lead-planner` stays the unlisted example.
4. `docs/guides/agent_session_reset_boundaries.md` and `docs/agent-monitoring/schema.md`: twelve seats, citing the decision, and any other doc a search finds.

## Out of Scope
Every other seat; the window and limits (283,000, 225,000, 275,000); the relaunch (owner) and the seat's own note (rpg-designer); the report after 10 compactions; the monitoring store switch, which has its own PR.

## Acceptance Criteria
1. The launcher gives `--autocompact 283000` and the env variable to exactly twelve instances, listed by name in the test; a thirteenth turns it red.
2. For a session bound to `rpg-designer`, the PreCompact hook, run as the real process, prints that seat's note path and writes one `precompact` row with its name, and crossing 225k gives the note line once.
3. `lead-planner` gets neither.
4. The only code change is the list and its comment.

## Related Tickets
TCK-20261224-COMPACTION-WINDOW-FOR-RPG-PLANNER (the pattern, #1293)

## Related Docs
docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md (`precompact`)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/context_size.py, tests/tools/

## Assumptions / Open Questions
Nothing changes for the running seat until the change is in its worktree, its note has the reread line, and the owner relaunches it.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The seat needs a manual `/clear` at 250k, an owner action each time.

## Approach
Extend the one seat list that the launcher, the context lines and the hook share. A PR of its own, so that a revert of the store switch does not take the seat off the list.

## Revert Path
Revert the commit and relaunch the seat; it returns to the 250k reset rule.

## Implementation Notes
- The list and its comment are the only code change.
- `lead-planner` stays the unlisted example.

## Test Summary
Light runner, on the head with the twelfth seat: test_context_pilot.py, test_session_launch.py, test_context_size.py, test_monitoring_append_only_shards.py, test_monitoring_store_only.py, test_real_token_usage.py and the agent-working paths guard: 201 passed. The hook process test ran for `rpg-designer`.

## Files Changed
- tools/sessions/context_size.py
- tests/tools/test_context_pilot.py, tests/tools/test_session_launch.py
- docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md

## Completion Summary
`rpg-designer` is on the compaction-window list (#1093 8028960831). Nothing changes for the running seat until the owner relaunches it.
