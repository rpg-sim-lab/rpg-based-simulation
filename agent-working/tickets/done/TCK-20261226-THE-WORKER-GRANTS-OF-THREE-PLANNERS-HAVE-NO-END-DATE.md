---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-WORKER-GRANTS-OF-THREE-PLANNERS-HAVE-NO-END-DATE
phase: done
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-THE-WORKER-GRANTS-OF-THREE-PLANNERS-HAVE-NO-END-DATE

## Title
The worker grants of three planners have no end date, and the guide gets four lessons of the first runs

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
files 2; src 0; layers 1

## Request Summary
The owner decided on 2026-12-26 that background workers replace the regular game and testing implementer seats on both hosts (#1093 8096321376, logged by the ubuntu lead with his words and the lead's reading). Asked by lead-planner-u24.

## Scope
1. `registries/session_authority.yaml`: the scope of the grants of testing-planner, rpg-planner and rpg-planner-ubuntu says "no end date" instead of "one-day trial"; quote and source name the new decision.
2. `docs/guides/cross_session_messages.md`: the same for the stop rules, and who may start workers.
3. The guide's section for a first worker: the planner writes the whole queue ask, no variable prefix, `tests/unit/tools` for a new `src/` file.

## Out of Scope
Every other limit: one worker at a time per planner, 90 minutes, 15 USD, no worktree removal, the stop rules, stop after any refusal. The grant of agent-working-planner-u24. Closing the seats.

## Acceptance Criteria
1. No text on main says that the worker grants end after one day.
2. The three grants differ from before only in the end date, the quote and the source.
3. The registry validates, and the role cards need no change.

## Related Tickets
TCK-20261226-A-WORKER-CHANGES-FILES-ONLY-WITH-EDIT-AND-WRITE

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
registries/session_authority.yaml

## Assumptions / Open Questions
The owner's words are short; "no end date" is the ubuntu lead's reading of them in 8096321376. The owner sees the literal diff before he merges.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The grants and the guide call the workers a one-day trial that ends 2026-12-27 13:30Z. The owner has since dropped the end time (#1093 8096321376).

## Approach
Change the end date only, cite the decision, and put the lessons of the first runs where a planner reads them before a start.

## Revert Path
Revert the commit; the grants are a one-day trial again. To stop all workers at once, remove the three grants.

## Implementation Notes
Edited by the planner by hand.

## Test Summary
- `tools.sessions.validate`: 0 findings. `generate_agents --check`: 0 drift, so no role card changes.
- Light script, the `tests/tools` files that name the grants or the guide, plus the headless runs and worker files: 725 passed.
- `tests/docs/test_lead_status_protocol.py`: not run here (the light script takes no `tests/docs`); CI runs it.

## Files Changed
- `registries/session_authority.yaml`
- `docs/guides/cross_session_messages.md`

## Completion Summary
The grants of testing-planner, rpg-planner and rpg-planner-ubuntu have no end date; every other limit is unchanged. The guide says so and carries the lessons of the first runs.
