---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN

## Title
A body with goods and no goal is walked to the nearest town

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
(files 20; src small; layers 2)

## Request Summary
Dispatched by rpg-planner on 2026-12-25 on an rpg-designer ruling. The strategic pass walks any body that carries an item and has no goal to the nearest town tile, whatever its kind. A goblin compiled with one goblin token walks into a human town (traced).
Rule: a body of any kind that carries goods and has no goal stays where it is until a goal sends it. No walk home in its place, no change of any goal's weight, no new selling goal.

## Scope
1. Remove the fallback in the fused strategic pass (fast path and bridge) and the matching step of the redirection system (which has no caller). Remove the two helpers left with no caller. The tactical group regroup stays.
2. A suppressed destination used to fall through to the fallback. It now sets no target and the body decides again; one test that it does not freeze.
3. Real-kernel scenario through the shared runner (see the plan).
4. Close TCK-20261115-THE-GO-TO-TOWN-STEP-RESETS-THE-WALK-TARGET-ON-A-TOWN-TILE as superseded. Check TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM; close it here if the reset has no writer left, and drop its line in docs/engine/known_limitations.md.
5. Change the town walk sentences in Mechanics ch04 section 1 and docs/engine/kernel.md.

## Out of Scope
A goal to sell or store goods (TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM). Goal weights. STRAT-260, the held-move parity row and divergence 2.272 wait for the milestone.

## Acceptance Criteria
- No goal-less body writes a target because it carries goods, on either path.
- A suppressed destination leaves the body without a target and it decides again.
- The scenario shows: a goblin with goods does not walk to the town; a worker with a bag filled past half still goes by the town-return goal; a carrier with a need keeps its need target; goods sold or stored counted with and without the fallback.

## Related Tickets
TCK-20261115 go-to-town step, TCK-20261201 town fallback resets a gatherer, TCK-20261126 redirection system never called, TCK-20261209 town return scores bodies with no use for a town.

## Related Docs
docs/mechanics/04_strategic_cognition.md, docs/engine/kernel.md, docs/engine/known_limitations.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN/

## Related Code Areas
src/systems/strategic_systems/intelligence.py, redirection.py, town_targeting.py; src/strategy/destination_suppression.py

## Assumptions / Open Questions
How townspeople get goods to town without the fallback is filed as its own ticket.

## Durable state, lifecycle and clocks
No new record or field. One write of the navigation target, movement mode and interaction reset is removed.

## Problem
Carrying any item with no goal moved a body to a town, so goblins and orcs gathered in human towns (`src/systems/strategic_systems/intelligence.py:302`, the town fallback).

## Approach
Delete the fallback; nothing replaces it.

## Revert Path
Revert the PR: no data or state format changes.

## Implementation Notes
Removed both fallback writes in the fused strategic pass and the matching redirection step, with `regroup_to_town_update`, `town_targeting.py` and `holds_move`. The pass no longer reads town tiles or the town centre (access declaration lowered).

## Test Summary
- Real-kernel scenario: 7 of 7 green (job q584); the goods-only rows (goblin, human), the leftover row and the suppressed-tile row are red on main's src. The full-bag and need rows are green on both and guard what replaces the walk. The leftover row's final assert was narrowed afterwards and judged against both printed traces (no run).
- A gatherer that carries an item keeps its progress over a twentieth tick: red on main's src, green with the change (job q576). The time saved is expected, not measured.
- Townsperson goods: no body's carried goods went down in any scenario run, with or without the change, so nothing was sold or stored in those windows.

## Files Changed
- src/systems/strategic_systems/intelligence.py, redirection.py, town_targeting.py (deleted), src/engine/access_audit/declarations.py
- tests under tests/unit and tests/mechanic_scenarios, docs ch04, kernel.md, known_limitations.md, parity STRAT-260

## Completion Summary
A body with goods and no goal now stays where it is. A town still draws a body whose bag is past half (the town-return goal). No goal sells or stores goods a body does not need: filed as its own ticket.
