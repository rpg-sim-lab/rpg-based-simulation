---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3
phase: inprogress
date: 2026-12-04
tags: [progression]
---

# TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3

## Title
Urban gate worlds have too few fights for any body to reach level 3 in a run

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner from levelling step 3 (owner #1045 7398417703; rpg-designer urban read 5457c8b1). In all three tuning rounds, urban_political's active fighters (most fights survived) survive only 3-4 fights, and 3 of 5 die by about t600. They pay the same XP per fight as crowded and frontier (about 70-120), but fighting is a short early burst. So B2 (level 3-4 in at least 2/3 of judged cells) stayed FAILED at 8/15 (I1, the landed interim values; urban 0/5). Raising XP to lift urban pushed a frontier goblin to level 5 (I3, the spread stop). This is an investigation: why does urban fighting stop early, and is that intended world design?

## Scope
- Investigate (read-only first, each run with its own S9): fight opens and closes over time per urban cell, why the active fighters die by about t600, and whether later urban fights are blocked (no hostiles in range, town safety, guards, lodging) or simply absent by world design.
- Report a cause and options to rpg-designer and the owner. No value or code change in the investigation itself.

## Out of Scope
XP amounts (the fight-XP ticket). The XP curve.

## Acceptance Criteria
1. A cause is shown with evidence (executed, cited by sha), or narrowed to named candidates.
2. Options are written for the designer and owner, with whether each is a world-data change or a code change.

## Related Tickets
TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/mechanics/01_entity_anatomy.md; data/content/progression/progression_settings.yaml

## Related Stored Artifacts
- /mnt/data2/rpg-measure/levelpace/i{0,1,2,3}/out/tabulation.out (sha256 6a2bd2d6, 3b6d4e5b, c0211bd4, 0e4c6f5f) and breadth_info.out (i1 83b7536e, i2 c8a782d8, i3 16329b73). Executed by lane A under S9s on #1045, verified by rpg-planner and the lead.
- Designer reads: .claude/handover/drafts/rpg-designer-levelling-step3-urban-read.md (5457c8b1), rpg-designer-levelling-step3-c-drift-and-recommendation.md (d81b1e74).

## Related Code Areas
data/worlds/urban_political*; src/ai/; src/engine/tactical.py

## Assumptions / Open Questions
Owner answer #1045 7398417703 ("Round 1 interim + tickets"). Pace target: reading (a), #1045 7381041879.

## Durable state, lifecycle and clocks
To be decided in the plan.

## Problem
See Request Summary.

## Approach
Design read by rpg-designer first, then plan, then a measured change with a works/doesn't signal.

## Revert Path
Data-only where possible; revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
