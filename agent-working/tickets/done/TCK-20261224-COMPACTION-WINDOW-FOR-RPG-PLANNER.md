---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPACTION-WINDOW-FOR-RPG-PLANNER
phase: done
date: 2026-12-24
tags: [process-improvement, agent-monitoring]
---

# TCK-20261224-COMPACTION-WINDOW-FOR-RPG-PLANNER

## Title
The two rpg-planner seats get the compaction window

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
Owner decision #1093 8027212283 (2026-12-24): auto-compact is extended to `rpg-planner` on u24. It widens 8025884441, which had left planners out. The terms and the threshold stay the same.

A second decision, #1093 8027965051 (2026-12-24), extends it to `rpg-planner-ubuntu` on the same terms; `lead-planner` and the other ubuntu planners keep the manual /clear.

## Scope
1. `tools/sessions/context_size.py`: add `rpg-planner` and `rpg-planner-ubuntu` to `COMPACTION_PILOT_SEATS` and both decisions' ids to its comment.
2. `tests/tools/test_session_launch.py`: the test that lists the exact names, now eleven; its name and docstring too.
3. `tests/tools/test_context_pilot.py`: `rpg-planner` is today's negative example in `test_other_seats_are_unchanged`; replace it there with `lead-planner`, and add both seats to the two tests that bind a real seat (note line once at 225k, hook process).
4. `docs/guides/agent_session_reset_boundaries.md` and `docs/agent-monitoring/schema.md`: eleven seats, citing the decisions, and any other doc a search finds.

## Out of Scope
`rpg-designer`, `lead-planner-u24`, `lead-planner`, the other ubuntu planners and the agent-working seats; the window and limits (283,000, 225,000, 275,000); the relaunch (owner) and the seat's own note (rpg-planner); the report after 10 compactions.

## Acceptance Criteria
1. The launcher gives `--autocompact 283000` and the env variable to exactly eleven instances, listed by name in the test; a twelfth turns it red.
2. For a session bound to `rpg-planner` or `rpg-planner-ubuntu`, the PreCompact hook, run as the real process, prints that seat's note path and writes one `precompact` row with its name, and crossing 225k gives the note line once.
3. `lead-planner` gets neither.
4. The only code change is the list and its comment.

## Related Tickets
TCK-20261224-COMPACTION-WINDOW-FOR-FOUR-MORE-U24-IMPLEMENTER-SEATS (the pattern, #1282)

## Related Docs
docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md (`precompact`)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/context_size.py, tests/tools/

## Assumptions / Open Questions
The branch must contain #1282. Nothing changes for the running seat until the change is in its worktree, its note has the reread line, and the owner relaunches it.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The seat needed five `/clear`s in one day, each an owner action.

## Approach
Extend the one seat list that the launcher, the context lines and the hook share.

## Revert Path
Revert the commit and relaunch the seat; it returns to the 250k reset rule.

## Implementation Notes
- The list and its comment are the only code change.
- `lead-planner` replaces `rpg-planner` and `rpg-planner-ubuntu` as the unlisted example.

## Test Summary
Light runner, on the head with the eleventh seat: test_context_pilot.py, test_session_launch.py, the other tests/tools files naming `context_size` and the paths guard: 199 passed. The hook process test ran for `rpg-planner` and `rpg-planner-ubuntu`.

## Files Changed
- tools/sessions/context_size.py
- tests/tools/test_context_pilot.py, tests/tools/test_session_launch.py
- docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md

## Completion Summary
`rpg-planner` and `rpg-planner-ubuntu` are on the compaction-window list (#1093 8027212283, 8027965051). Nothing changes for a running seat until the owner relaunches it.
