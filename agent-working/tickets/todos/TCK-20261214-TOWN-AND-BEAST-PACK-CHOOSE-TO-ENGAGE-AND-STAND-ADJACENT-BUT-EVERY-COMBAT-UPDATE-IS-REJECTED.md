---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED

## Title
town_council and wild_beast_pack choose "engage" thousands of times and stand adjacent, but every combat update between them is REJECTED: counts first

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 3; src 0-60; layers 2

## Request Summary
Side observation from the combat-vanishes trace (lane B, 2026-12-14; captures /mnt/data2/rpg-measure/combat-trace/1214-134525, analysis analyse.out 4ee96db5 and analyse_hunt.out 0be8ab5f). Worlds sandbox_world_seed42_1000t and unit_faction_tension_seed42_1000t, offsets k1..k7, both before (f2c89cdaf) and after (5f3a0d0f1) #1123:
- town_council and wild_beast_pack bodies make thousands of "engage" posture decisions (CombatEngagementDecisionService.evaluate) toward each other, and are adjacent for 57-72 pair-ticks per run before (3 after).
- They never damage each other: their combat updates are REJECTED. Every damaging hit in all 28 runs is town_council hunting wild_fauna.
- Present on both sides, so not from #1123.
P1 (rpg-planner, 2026-12-14, after lead-planner-u24's finding): the owner puts RPG core first (11-24) and wants every action to come from the brain (12-09). A brain that picks engage thousands of times and never lands a blow wastes cognition in a core system and skews any combat or ambition measure.
Possibly the engagement decision and attack legality disagree on hostility (compare DEV-016 in docs/guidelines/intentional_divergences.md, TCK-20261006-WILD-BEAST-PACK-LEGALITY-IS-ONE-WAY-HERO-CAN-ATTACK-IT-IT-CANNOT-ATTACK-HERO). It could also be intended (e.g. range or posture); not established.

## Scope
1. From the kept captures: count engage decisions, adjacency pair-ticks and REJECTED updates per pair and the rejection reason, if recorded. A new capture of the reason needs its own host ask.
2. Read the engagement decision's hostility test and the legality or apply-path check side by side (file:line).
3. Classify: a defect (one predicate for both, with a test) or intended (record why, Bible chapter 02).

## Out of Scope
- Combat balance.
- TCK-20261107-A-COMBAT-ENGAGE-PROJECT-TARGETS-A-BODY-TACTICAL-NEVER-SEES-AS-HOSTILE (strategic vs tactical hostility; related, separate).

## Acceptance Criteria
- The rejection reason is named with counts.
- Either a fix with a reproducing test and a SimQ anchor sample re-measure on the affected keys, or a recorded intended-behaviour line in docs/mechanics/02_combat_laws.md.

## Related Tickets
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE (found it)
- TCK-20261107-A-COMBAT-ENGAGE-PROJECT-TARGETS-A-BODY-TACTICAL-NEVER-SEES-AS-HOSTILE
- TCK-20261006-WILD-BEAST-PACK-LEGALITY-IS-ONE-WAY-HERO-CAN-ATTACK-IT-IT-CANNOT-ATTACK-HERO

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/guidelines/intentional_divergences.md (DEV-016)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/combat-trace/ (captures and analysis outputs)

## Related Code Areas
- src/domains/combat_engagement/
- src/engine/legality.py

## Assumptions / Open Questions
- Assumes the REJECTED status in the capture is the apply path's rejection, not the spy's reading.

## Durable state, lifecycle and clocks
N/A for counts; a fix keeps legality on the authoritative apply path.

## Problem
Two hostile groups keep choosing to fight and meet, but no blow lands.

## Approach
Counts and a side-by-side code read first, then fix or document.

## Revert Path
A fix reverts as one commit; a finding is doc-only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
