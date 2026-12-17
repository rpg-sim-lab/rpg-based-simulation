---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS
phase: done
date: 2026-12-17
tags: [combat]
---

# TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS

## Title
A held move with no target and no arrival rule never ends

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
Planned: files 5; src 10-60; layers 1. Actual: 1 src file, 2 test files, 6 doc files.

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
- Resolved: dispatched as a Milestone 1 hard item (owner #1093 7792009335).

## Durable state, lifecycle and clocks
Held move payload on the entity task; no new durable field expected.

## Problem
A held move with no named target and no arrival rule has no end of its own: `MovementCandidateSelector.arrived_in_area` (src/engine/candidate_selector.py:225) returned False for it, so `move_ends_here` (:247) never ended it. The body stands until an unrelated wake fires.

## Approach
One rule as the fall-through of `arrived_in_area`: a move with no arrival rule of its own that names no entity ends within one tile of its `target_position` (alternative B, end after N ticks without progress, not taken). No reason string is added for the class.

## Revert Path
Revert the one rule commit; tests and docs revert with it.

## Implementation Notes
Rule in `arrived_in_area` as its fall-through; `KEEP_WALKING`'s exact-point check moved there from `move_ends_here` so the fall-through means "no rule of its own". Three assertions reversed (WANDER/OBJECTIVE/reasonless near its point, radius-less REGROUP, the reasonless control).
The near-wild walk harness (test only, rpg-planner ruling 12-17) issues `KEEP_WALKING` and reissues it while the arm's goal is unmet; its assertions are unchanged.
Divergence id clash: lane A's S3 branch also took 2.274. Whichever PR merges second renumbers to 2.275 on merging main, in every reference (test docstrings, this ticket, kernel.md, combat_movement.yaml, the source comment) and reruns `make docs-registry` (rpg-planner 12-17).

## Test Summary
- q75 (head fe6ed0b79, base a4d5ac101): contracts 17 kept, mypy 0 new, ruff 0 new, code health no new rows; 64 @slow tests ran (61 passed, 1 xfail, 1 xpass, 1 skip); hunger P1 passed in three worlds; no LONG no-target hold in the three s42 worlds on head or base; stuck body-ticks unchanged (13, 14, 3). Two head-only reds in the near-wild scenario.
- q79 (tick trace): both reds came from a harness that relied on a held-for-ever staged move.
- q80 (head e6bd754d9): the near-wild file 4 passed; tests/mechanic_scenarios 242 passed, 2 xfail, 1 xpass; tests/unit/engine 2117 passed, 3 skipped, 1 failed only in the group run (passes alone on head and base). Positive control: hold_probe_v1 on 30186b082 reports body 19 LONG ON, 690 ticks.
- Merged origin/main (af2de310a) afterwards; src, data and config are identical to e6bd754d9, so CI is the run on the merged head.

## Files Changed
- src/engine/candidate_selector.py
- tests/unit/engine/test_move_completes_on_arriving_in_its_area.py, tests/mechanic_scenarios/test_near_wild_is_survivable_deep_wild_is_not.py
- docs/engine/kernel.md, docs/engine/contracts/tactical_contract.md, docs/guidelines/intentional_divergences.md (2.274, amendments to 2.113 and 2.273), docs/parity_ledger/combat_movement.yaml (COMB-371, COMB-370)
- docs/mechanics/04_strategic_cognition.md, docs/world_rules/life-body/survival-needs.md

## Completion Summary
A held move that names no entity and has no arrival rule of its own now ends within one tile of its point. Limits: stuck counts are unchanged (this rule targets no-target holds); the long-hold count in the three headline worlds is 0 on base as well as head, so acceptance rests on the unit test and the q80 positive control; a walk that never gets within a tile of its point is not bounded.
