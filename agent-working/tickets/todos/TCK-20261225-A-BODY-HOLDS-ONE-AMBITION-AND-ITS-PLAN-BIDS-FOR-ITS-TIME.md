---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME
phase: open
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME

## Title
A body holds one ambition, and its plan bids for its time

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 14; src L; layers 3

## Request Summary
Slice 6: no body has a lasting aim; almost all its time goes to survival and roaming. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. One active ambition per body, with a strength from 0 to 1. People: grow strong, get rich, see the world. Wolves: hold their land, hunt larger prey, leave for new land. All as data rows.
2. A seeded draw picks the ambition among those weighing at least half as much as the best, and the plan among those within 25% of the best.
3. "Follow my plan" bids 25 + 25 x strength; when the step's own goal bids for the same target the higher counts, never the sum.
4. Prey chosen by size: one target rule read from data, no kind in code.
5. A reached target leads to a new draw.

## Out of Scope
Several ambitions at once and vectors (full C3). Answers to a failure (slice 7). Weariness (7b).

## Acceptance Criteria
- Real kernel, a person and a wolf: a body with an ambition does its steps while idle and leaves them for danger and hunger; the control without one does not.
- The same seed twice gives the same world. Nothing about danger or a pressing need is ever drawn.
- A second, different case is added by a data row only, with no code change.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP
- TCK-20261207-COGNITION-C0-DEFECTS-AND-CLEANUP-WITH-ONE-RNG-SUB-ID-REGISTRY (the registry first)
- TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS (read its counts first)
- TCK-20261207-COGNITION-C3-BODIES-HOLD-AMBITIONS-AS-VECTORS-SCALED-BY-ABSTRACTION
- TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD (crafting has no way to start; its dated note, 2026-12-25)

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
None beyond the first values in the build order.
- 2026-12-25, for the crafting ambition (read by rpg-planner-ubuntu, not run): no body in a compiled world has a craft wish, and none ever learns a recipe. How a body learns one is not part of this slice. rpg-designer's direction (2026-12-25, not a ruling to build): from somebody who knows it, at that one's workplace, for a price and some days of work there; bodies whose role is a craft start with the recipes of their role, as data. It is designed when "become a master of a craft" gets its ambition row. When a craft wish exists, the material it asks for is kept by the "what can this body spare" rule of the selling goal, and it becomes spare from hunger 85 when the body can neither eat nor pay (rpg-designer, 2026-12-25).

## Durable state, lifecycle and clocks
The ambition record on the body: kind, target, strength, tick held since. Reviewed with the plan and weariness records before slice 5.

## Problem
The body cannot want anything that lasts.

## Approach
The data model of the design's section 2, cut to one ambition.

## Revert Path
Revert the merge commit.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Ambitions come after T1 and T2 in the owner's order. Keep in mind: Its first aims must be grow strong and see the world (8118261397).

## Test Summary

## Files Changed

## Completion Summary
