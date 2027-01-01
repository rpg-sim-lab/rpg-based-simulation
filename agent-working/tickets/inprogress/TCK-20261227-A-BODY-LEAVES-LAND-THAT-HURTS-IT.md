---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT
phase: inprogress
date: 2026-12-27
tags: [strategy]
---

# TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT

## Title
A body leaves land that hurts it

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 8; src 80-250; layers 2

## Request Summary
Asked by rpg-planner, 2026-12-27. No work before rpg-planner sends it.

A region with a hazard takes health from most bodies on it, and nothing in the choice of goals knows this. Bodies stand there with no goal, or walk there for a goal, and die.

## Scope
1. Write the design first. One goal, weighed against the other goals by what the land costs this body: no reflex, no threshold branch, no kind or role in the test.
2. The design also covers a goal whose target lies on land that hurts the body.

## Out of Scope
- Where a body rests: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES (divergence 2.320).
- How much damage a body takes: TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE.
- New hazards or other hazard levels.

## Acceptance Criteria
- Real kernel, two kinds on the same harmful land: the one it harms leaves by its own choice, the one that endures it stays; control: the same land with no hazard.
- A strong enough other goal still keeps a body there.
- A goal's target on harmful land is weighed with that cost.
- The PR body has its SimQ coverage line.

## Related Tickets
- TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE
- TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
- TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER

overlap scan: the todos about hazards were read. The first covers the damage, the third the steps of a fight; none covers leaving.

## Related Docs
- docs/plans/systemic_world/v1_disclosure.md (H1: subjects do not leave or avoid a draining regional hazard)
- docs/world_rules/space-environment/environment.md (ENV-08)
- docs/mechanics/05_world_evolution.md (Hazard Impacts)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES

## Related Code Areas
src/ai/goals/scorers.py, src/world/environment.py, src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Does a body know a hazard only by feeling it, or also from memory or from others? For the design.

## Durable state, lifecycle and clocks
To be named in the design; none known to be needed.

## Problem
Seen on `frontier_living_world`, main 64421f78f, governor pinned:
- Seed 42, goblin 23: no goal from t78 to t158 on the haunted battlefield (level 4), health 31 to 21; it then rested there and died at t346.
- Goblins 23 (seed 42), 28 (seed 43) and 30 (seed 43) were led onto that land by the `own_land` goal: its target tile lies there.
On the branch of the recover ticket (8fec89741), seeds 42 to 47, 3000 ticks: 42 hazard deaths, 14 of them with a goal other than recover or with none (hunger 8, retreat 4, none 2).

## Approach
To be written in the design.

## Revert Path
Revert the PR.

## Implementation Notes
The paths of the bodies are kept on the ubuntu host with rpg-planner-ubuntu.

## Test Summary

## Files Changed

## Completion Summary
