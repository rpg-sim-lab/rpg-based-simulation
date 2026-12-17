---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS
phase: inprogress
date: 2026-12-17
tags: []
---

# TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS

## Title
A held move with no target and no arrival rule never ends

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src 10-60; layers 1

## Request Summary
Found by lane B's held-move work (TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED, host runs q71 and q72; outputs /mnt/data2/rpg-measure/held-move/tail_kit_v2, body probe v3). On head 30186b082 (crowded_frontier s42), body 19 holds a STALEMATE_BREAK move (WANDER, no target_id; written tactical.py:484 via tactical_hold.py:60-68) at one position for 690 ticks, 452-1141. holds_move was never called for it, so the held-move fix's town-walk suppression did not cause it. It ended only because the need wake fired. The untracked-hold end the fix added (a named target dead, inactive or gone, ruling A) does not apply: the move names no entity. Divergence 2.113 (end on arriving in the area) does not cover this reason either. On base and on head 6cec8cf6e the trajectory differs and no such hold occurs in that run, so the class is present in code but not shown fixed.

## Scope
- List every writer of a held ENTITY_MOVE that carries no target_id, and the end rules that apply to each (arrival 2.113/2.254, wake, task end).
- One general end rule for a held move that has neither a named target nor an arrival rule (for example: it ends on reaching its target_position, or after the stale-ticks bound of tactical_contract.md §5). The rule is chosen in the plan; no case-specific fix (#1045 7505730069).
- Unit tests in tests/unit/engine; tactical_contract.md / kernel.md text; divergence entry; combat_movement.yaml row; a limits line until merged.
- Behaviour kit per the owner rules (stuck/holding headline, SimQ sample, @slow in touched domains, hunger rows).

## Out of Scope
- Holds that name an entity (covered by ruling A in the held-move ticket).
- Changing what cover or guard holds mean when they do have an end rule.

## Acceptance Criteria
- Ruled 2026-12-17 (rpg-planner, after lane B's trace): a held move with no target_id and no arrival rule of its own ends within one tile of its target_position; moves with their own arrival rule (flights, leash, cohesion radius, KEEP_WALKING exact tile) are unchanged.
- In the three s42 headline worlds at 5000 ticks (probe like body_probe_v3), LONG stationary holds (>=20 ticks, <=2 positions) of no-target moves ON their point (within 1 tile): 0 on head. OFF-point holds are reported; any >=20 ticks becomes a follow-up (alternative B: end after N ticks without progress).
- The rule names no reason string and no body.
- Tests, docs, divergence and parity rows in the same change.

## Related Tickets
TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED; TCK-20261011-A-HELD-MOVE-STANDS-FROZEN-AFTER-ARRIVING-IN-ITS-AREA; TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS.

## Related Docs
docs/engine/contracts/tactical_contract.md §5; docs/engine/kernel.md (Sticky-Task); docs/guidelines/intentional_divergences.md 2.113, 2.254, 2.273.

## Related Stored Artifacts
/mnt/data2/rpg-measure/held-move/tail_kit_v2 (kit.log, body/*.json).

## Related Code Areas
src/engine/candidate_selector.py (tracked_move_complete); src/engine/tactical.py; src/engine/tactical_hold.py; src/core/movement_modes.py.

## Assumptions / Open Questions
- Whether the M1 HARD item covers this class is a lead/owner question; filed P1 and held for that answer.

## Durable state, lifecycle and clocks
Held move payload on the entity task; no new durable field expected.

## Problem
A held move with no named target and no arrival rule has no end of its own. The body stands until an unrelated wake fires.

## Approach
Decided in the plan after the writer list.

## Revert Path
Revert the one rule commit; tests and docs revert with it.

## Implementation Notes
Rule in `arrived_in_area` as its fall-through; `KEEP_WALKING`'s exact-point check moved there from `move_ends_here` so the fall-through means "no rule of its own". Three assertions reversed (WANDER/OBJECTIVE/reasonless near its point, radius-less REGROUP, the reasonless control).
The near-wild walk harness (test only, rpg-planner ruling 12-17) issues `KEEP_WALKING` and reissues it while the arm's goal is unmet; its assertions are unchanged.
Divergence id clash: lane A's S3 branch also took 2.274. Whichever PR merges second renumbers to 2.275 on merging main, in every reference (test docstrings, this ticket, kernel.md, combat_movement.yaml, the source comment) and reruns `make docs-registry` (rpg-planner 12-17).

## Test Summary

## Files Changed

## Completion Summary
