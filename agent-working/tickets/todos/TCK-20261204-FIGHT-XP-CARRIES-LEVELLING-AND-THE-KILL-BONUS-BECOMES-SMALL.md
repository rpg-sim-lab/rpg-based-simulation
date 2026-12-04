---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL
phase: open
date: 2026-12-04
tags: [progression]
---

# TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL

## Title
Fight XP carries levelling, and the kill bonus becomes small, so one kill is not a level

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Filed by rpg-planner from levelling step 3 (owner #1045 7398417703). Step 2's grant shape pays the kill bonus at 2x the fight grant, so one scale cannot separate the busiest fighters from one-time winners. At the interim values (I1: fight 25, kill 50, quiet 40), 75%/67%/51% of fighting survivors (crowded/frontier/urban) end at level 2+, and 42 bodies reach level 2 within their first fight. At I2 (41/82) one level-1 kill pays a full level and 112 bodies level within their first fight: the owner's rejected option C ('most survivors reach level 2'). rpg-designer: the root cause is the step 2 shape (d81b1e74).

## Scope
- Change the grant shape so that repeated survived fights carry level progress, and a single kill does not. For example a small kill bonus, fight XP that grows with fights survived, or a cap on one brawl's pay.
- rpg-designer writes the design read first. Re-measure on the 15 gate cells with the step 3 kit (evidence/levelling-pace-kit) and its bands, plus the breadth lines.

## Out of Scope
The XP curve (owner (a): the curve stays). Urban fight count (its own ticket). Combat balance.

## Acceptance Criteria
1. Pace (a) holds on the gate cells: level 2 within a day for the active fighter, level 3-4 by the run end, none at level 5.
2. Level 2 within its first fight drops well below I1's 42 (target set in the plan from the designer's read). The share of fighting survivors at level 2+ is below a plan-set line, so it is no longer option C.
3. Every XP point is traced (untraced 0), and the revert is data-only.
4. Any test-expectation change is an owner ask.

## Related Tickets
TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/mechanics/01_entity_anatomy.md; data/content/progression/progression_settings.yaml

## Related Stored Artifacts
- /mnt/data2/rpg-measure/levelpace/i{0,1,2,3}/out/tabulation.out (sha256 6a2bd2d6, 3b6d4e5b, c0211bd4, 0e4c6f5f) and breadth_info.out (i1 83b7536e, i2 c8a782d8, i3 16329b73). Executed by lane A under S9s on #1045, verified by rpg-planner and the lead.
- Designer reads: .claude/handover/drafts/rpg-designer-levelling-step3-urban-read.md (5457c8b1), rpg-designer-levelling-step3-c-drift-and-recommendation.md (d81b1e74).

## Related Code Areas
src/progression/combat_xp.py; src/engine/pipeline_phases/fight_record.py; data/content/progression/progression_settings.yaml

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
