---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20270101-A-PLANT-EATER-STARVES-BESIDE-A-BARE-PLANT
phase: open
date: 2027-01-01
tags: []
---

# TCK-20270101-A-PLANT-EATER-STARVES-BESIDE-A-BARE-PLANT

## Title
A plant eater stands hungry beside a plant it has eaten bare

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 20-80; layers 2

## Request Summary
Found by rpg-planner in a daily run: a plant eater loses health on one tile for more than 1,200 ticks with the same hunger goal, then walks off and eats elsewhere. rpg-planner handed the ticket to rpg-planner-ubuntu on 2027-01-01, for the batch "a hungry body that cannot eat here now goes on in the way that can help".

## Scope
1. A trace with the body's hunger and the plant's state. That the plant was bare and the body waited for it to grow is inferred, not seen. If the trace shows another cause, stop and say so.
2. If confirmed: a bare plant is a place that cannot help now, so it asks the wait-or-go comparison that exists (the rough wait against the walk to another plant it knows, or a search). No second rule.

## Out of Scope
Food yields and regrowth times.

## Acceptance Criteria
- [ ] The cause is shown on a trace before the change.
- [ ] Real kernel, two kinds of plant eater: beside a bare plant and knowing a nearer way than the wait, the body goes there and eats.
- [ ] Control: it stays when the other plant is farther than the wait.

## Related Tickets
- TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL (same batch)
- TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE (built the wait-or-go comparison)
- TCK-20261209-A-FORAGER-WITH-FOOD-THREE-TILES-AWAY-KEEPS-FORAGE-OPEN-AND-NEVER-EATS (may be the same cause; not checked)

## Related Docs
docs/mechanics/04_strategic_cognition.md (known places, leaving a crowded place)

## Related Stored Artifacts
None.

## Related Code Areas
`src/engine/wait_or_go.py`, `src/ai/goals/opening_steps.py` (the forage step)

## Assumptions / Open Questions
Part of the span is night, so the search closed for darkness may be a second cause.

## Durable state, lifecycle and clocks
None expected.

## Problem
Daily run 53050047176, lifecycle_full_coverage_world seed 42, body 42 on tile (58, 44), full health 20: from tick 4,158 to 5,358 its health falls from 18 to 14 on one tile. It walks off at 5,730 and eats near 5,941.

## Approach
First the trace, then the comparison that exists.

## Revert Path
Revert the pull request.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
