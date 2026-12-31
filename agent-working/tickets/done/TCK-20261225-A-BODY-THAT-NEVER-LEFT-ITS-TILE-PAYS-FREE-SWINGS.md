---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-THAT-NEVER-LEFT-ITS-TILE-PAYS-FREE-SWINGS
phase: done
date: 2026-12-25
tags: [engine, combat]
---

# TCK-20261225-A-BODY-THAT-NEVER-LEFT-ITS-TILE-PAYS-FREE-SWINGS

## Title
A body whose step is blocked pays opportunity attacks although it never left its tile

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 0-50; layers 2

## Request Summary
Seen while tracing the pocket scene for TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (orc and shopkeeper walled into a closed
two-tile pocket, probe on head 6ba4a49be). The shopkeeper stood on one tile for the whole run and took free swings of 17 hp at t8, t9, t10 and t11
(t10 also an ordinary swing), and died at t21. Both placements (orc at x=18 and x=19) give the same rows.

Mechanism, confirmed by reading `MovementSystem._resolve_move_ladder` (`src/engine/movement.py`), nothing run for it: a step that fails adds 1 to
`wait_count`, and at `wait_count >= 5` sets `replan`. The early return for a failed step is `if not success and not replan`, so a replanning failed
step goes on to the opportunity-attack check (`_resolve_opportunity_group`) with no destination. A failed step also adds to `wait_count`, so every
later blocked step takes the same path. `movement.py` is unchanged from main by the branch that found this.

## Scope
A step that does not move the body draws no opportunity attack. The replan itself (clearing the target and path) stays.

## Out of Scope
- The brain issuing move steps from a closed pocket.
- The felt-lethal hold and evasive flight rules.

## Acceptance Criteria
- [x] A blocked step with `wait_count >= 5` and an engaged hostile draws no opportunity attack, and still clears the target.
- [x] Replaced by the owner's decision #1093 8178325408: no step draws one.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (where it was seen)
- TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK

## Related Docs
docs/mechanics/02_combat_laws.md (disengagement)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
- src/engine/movement.py

## Assumptions / Open Questions
- Trace rows: `pocket_orc_x18` and `pocket_orc_x19` (probe output kept outside the repo), ticks 8 to 11 and 21. The link from those rows to the branch above is inferred from the code and the timing.
- Whether any test or pinned run relies on the present swings is not checked.

## Durable state, lifecycle and clocks
None added. `navigation.wait_count` is read as it is today.

## Problem
A body that cannot move is struck as if it were disengaging, four ticks running in the traced scene.

## Approach
Skip the opportunity-attack step when the step failed, after the replan's counters are set.

## Revert Path
Revert the commit; no stored state changes.

## Implementation Notes
(not started)

## Test Summary
(not started)

## Files Changed
(not started)

## Completion Summary
Closed without code of its own: TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP removed the free blow, so a blocked step cannot draw one.
