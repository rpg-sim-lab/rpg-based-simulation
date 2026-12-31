---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS
phase: inprogress
date: 2026-12-31
tags: []
---

# TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS

## Title
A small push counts over the levels

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
M

## Request Summary
Found by the fresh review of TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS and ruled by rpg-designer (2026-12-31): each level places whole points and is rounded by itself, so a push that is too small for a whole point vanishes at every level. For an attribute with weight 1 (perception, spirit) about 77 of 100 dwarves and 78 of 100 humans have exactly the usual number after five levels. A reason that vanishes every time does nothing.

## Scope
1. When the points are placed one by one, the fixed 0.5 in "weight / (points got + 0.5)" becomes a number d between 0.01 and 1: one seeded draw per body and attribute, stepped with the level (the fraction part of draw + level x 0.618). Nothing is stored, no memory of past points.
2. The step 0.618 and the least 0.01 are data beside the other numbers of the level-up choice; a wrong one stops the load.
3. The reasons the level_up event names stay readable: a point that only the rounding moved is not named as a reason.

## Out of Scope
New reasons, other weights, points already placed, more luck in a level.

## Acceptance Criteria
- Over 300 or more calculated bodies the average of every attribute stays as today, within 0.2 points after five levels.
- A body's total follows its own weights more closely than today, and spirit and perception spread. By calculation (10,000 bodies, ordinary random numbers, five levels): exactly the usual number of spirit falls from 78 to 28 of 100, the correlation with its own weight rises from 0.72 to 0.91.
- A small lasting push (0.2 on an attribute of weight 1) shows after five levels in the average of its bearers, and not today: control with the fixed 0.5.
- One real-kernel scene, two kinds: two bodies of one kind with different lives or tastes end with different spirit or perception after several levels.
- The PR body has the Watch / Wrong if line (taken over from spirit: wrong if every body of a kind has the same spirit after five levels) and the SimQ coverage line.

## Related Tickets
- TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS (before), TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE (after), TCK-20261229-INTELLIGENCE-AND-WISDOM-TAKE-POINTS-FROM-A-BODY-WITH-MAGIC (profits: small weights too)

## Related Docs
- docs/mechanics/01_entity_anatomy.md (Level Up Rewards), docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/level_up_choice.py; data/content/progression/progression_settings.yaml

## Assumptions / Open Questions
A fresh draw at every level was compared and is weaker (correlation 0.85). Tests that hold exact splits need the draw held still by data, not new numbers.

## Problem
See the summary.

## Approach
None

## Revert Path
Revert the pull request.

## Implementation Notes
- `level_up_choice.py`: `_roundings` gives d per open attribute and level (draw purpose 2, tick 0); `_place_points` takes it.
- Reasons: an attribute counts as raised only when it got more than its share and its summed weight share also asks for more than it, so a point from the rounding alone names no reason. With none raised, all open attributes are weighed, as before.
- Exact-split tests replace `_roundings` through `tests/helpers/level_up.hold_rounding_still`: data alone cannot hold the draw still. No expected split changed.
- Averages, five levels, human bodies, stepped minus fixed 0.5 (strength, vitality, endurance, agility, perception, spirit): over 300 bodies +0.03, -0.01, +0.10, +0.21, -0.23, -0.10; over 3000 bodies +0.01, +0.02, +0.07, +0.08, -0.09, -0.09. The test compares over 3000.
- SimQ coverage: the PR adds no new logic to record (the level_up event already carries points and reasons).
- Watch: how perception and spirit differ between bodies of one kind. Wrong if: every body of a kind has the same spirit after five levels, or the average of an attribute moves.

## Test Summary
Queued checks on the commit; see the PR.

## Files Changed
`src/engine/level_up_choice.py`, `src/content/settings_schema.py`, `src/content/progression_settings.py`, `data/content/progression/progression_settings.yaml`, the tests of the level-up choice (two new files), Bible chapter 01, the attribute progression contract, intentional divergences 2.352.

## Completion Summary
Not started.
