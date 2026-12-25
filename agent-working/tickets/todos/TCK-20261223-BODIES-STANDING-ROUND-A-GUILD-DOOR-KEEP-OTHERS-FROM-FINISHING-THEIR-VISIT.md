---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-BODIES-STANDING-ROUND-A-GUILD-DOOR-KEEP-OTHERS-FROM-FINISHING-THEIR-VISIT
phase: open
date: 2026-12-23
tags: []
---

# TCK-20261223-BODIES-STANDING-ROUND-A-GUILD-DOOR-KEEP-OTHERS-FROM-FINISHING-THEIR-VISIT

## Title
Bodies standing on every tile beside a guild keep others from finishing their visit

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
files 5; src S; layers 2

## Request Summary
Seen while tracing R3b (rpg-implementer-ubuntu, 2026-12-23, saved kit data, one run). rpg-planner asked for it as its own ticket if the guild fix does not cover a full door. It does not: the guild fix changes a score, and the give-up ticket leaves OCCUPIED records out on purpose (a 10-tick wait).

swamp_border_world, seed 42, 200 ticks, offset 0, commit 3b57a3401: bodies 4, 9, 11 and 13 stand on all four tiles beside the guild (15,31) from tick 66 to at least tick 78. Bodies 2 and 7 come for a guild visit and never finish it (projects suspended at ticks 78 and 73). On the base commit d4b3f3b4c the ring opens by tick 70 and both visits complete (ticks 68 and 71).

That the ring is what stops bodies 2 and 7 is an inference from positions. It is not proven. R3b only makes the case show: the hire cost it removes changes who follows whom, so body 11 stays where it is.

## Scope
1. Prove or reject the cause: what bodies 2 and 7 are refused, by whom, and why the four stay (finished, waiting, or no other goal).
2. Say how common it is: other buildings with a service, other worlds, how many ticks.
3. Only then a design question to rpg-designer: does a body that has finished leave the door, does a visitor wait or go elsewhere, or does the door serve from further away?

## Out of Scope
- Any change to guild scores (TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES).
- Closing a place in goal choice (TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE).
- A rule for guilds only: the answer holds for any service door.

## Acceptance Criteria
- The cause is stated with the refusal records of bodies 2 and 7.
- A count over the kit worlds says how often a service door is fully ringed and for how long.
- If a rule is ruled: a mechanic scenario in which four idle bodies ring a door and a fifth still gets served, red before and green after.

## Related Tickets
- TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES
- TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE
- TCK-20261031-A-SLEEPER-HOLDS-A-DOOR-OR-SERVICE-TILE (done; the sleeper case)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md 2.155

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/service_reach.py
- src/engine/service_admission.py

## Assumptions / Open Questions
- Not dispatched. It waits for the R3b, 8d and guild landing chain.

## Durable state, lifecycle and clocks
None expected for steps 1 and 2.

## Problem
A service door has four tiles. Bodies that stay on them can shut everyone else out.

## Approach
Measure first, then one general rule from rpg-designer.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20261021-A-CROWDED-SERVICE-DOOR-BLOCKS-A-STARVING-SUBJECT: name, with evidence, why a crowded service door (not only the guild's) blocks a starving body; no starvation from a door occupancy block in the three gate worlds at seeds 42 to 46; no unexplained drift, and N14 closed with numbers.
