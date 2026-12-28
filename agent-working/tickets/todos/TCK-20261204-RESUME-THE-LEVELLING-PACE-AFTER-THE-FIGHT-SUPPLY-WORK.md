---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK
phase: open
date: 2026-12-04
tags: [progression]
---

# TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK

## Title
Resume the levelling pace once the gate worlds supply enough fights, starting with why the leaders die mid-run

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner per the owner's decision "Land fix, pause pace" (#1045 7407486804).

Fight-XP round 1 (fight 40, kill 8, cap 1.5; S9 7405811151; tabulation /mnt/data2/rpg-measure/fightxp-shape/i1/out/tabulation.out, sha256 06d5cf76de4a54f246681b86d58e3236a97f74c434d60400e4bf3aa70ad00363, executed) fixed first-fight levelling (0 against 42). It lands as the fix under TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL. It missed the pace:
- level 3-4 by the run end in only 5 of 10 crowded and frontier cells (target 7);
- the leaders with 6-10 survived fights stalled at L2, and 4 of those 5 died at t2168-2636 with 189-317 XP;
- every leader with 12 or more survived fights reached L3-4 (rpg-designer's read, drafts 09613b52).

So the pace is limited by fight supply and leader survival, not by the XP shape alone. The pace work resumes after the fight-supply work.

## Scope
1. **First, the leader-death read** (owner-endorsed direction; its own S9): for the 4 clustered leader deaths in i1 (crowded s42 and s43, frontier s42 and s45), record death_reason, the killer and its kind, hunger, fatigue and HP over the last 300 ticks, and the last tasks. Read existing outputs first; re-run the cells under a HOST GO only if the outputs don't hold the answer.
2. Once the fight-supply tickets land (the urban fight count, the caravan guards, and any enemy-replenishment or survival work they lead to): re-measure the pace on the gate cells with the fight-xp-shape kit (evidence/fight-xp-shape-kit e47877df). A new owner ask covers the targets, including rpg-designer's T3' argument and option C (drafts 09613b52), which stay shelved until then.

## Out of Scope
Changing the XP shape before the fight-supply work lands. Combat balance.

## Acceptance Criteria
1. The leader deaths' cause is shown with executed evidence, and said to be combat or not.
2. After the fight-supply work, the pace is re-measured, and the targets are re-asked of the owner before any tuning.
3. The slow corpus test `test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability` (FE123), red on main for PROGRESSION and NARRATIVE since before #955, is owned here as a known red (rpg-planner ruling 2026-12-05, moved from TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2). When the pace tune lands, re-read FE123 on main and take its re-anchor to the owner, or say why it stays red. (2026-12-27, rpg-planner: the test no longer exists on main, so this point is void.)

## Related Tickets
TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL (landed fix); TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3; TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS.

## Related Docs
docs/mechanics/01_entity_anatomy.md §5; docs/engine/known_limitations.md §1.2.

## Related Stored Artifacts
/mnt/data2/rpg-measure/fightxp-shape/i1/out; .claude/handover/drafts/rpg-designer-fight-xp-i1-read-and-c-design.md (09613b52).

## Related Code Areas
src/progression/combat_xp.py; data/content/progression/progression_settings.yaml; the gate world data.

## Assumptions / Open Questions
"Fight supply" is defined in rpg-designer's design note (.claude/handover/drafts/rpg-designer-fight-supply-design-note.md, sha256 d435d9db7c4cf81f9d471b8a2763abd01e5766240943f565722d2a19f0072eb2): opponents return through their own origins (no respawn timers), occasions bring fighters together (grouped by motive), and veterans survive between fights. It defines measures S1-S5 per world across 4 run quarters, with every number set from a baseline read on main before any change. The pace resumes when fights happen in every quarter, the pool is not exhausted, and veterans' non-combat deaths are rare.

## Durable state, lifecycle and clocks
None for the read. Option C would add a durable counter, under its own ask.

## Problem
The levelling pace misses its target because leaders die mid-run and fights run out.

## Approach
Read the leader deaths, wait for the fight-supply work, then re-measure.

## Revert Path
N/A until a change is proposed.

## Implementation Notes
- 2026-12-13 (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): the grade anchors of all 81 keys were re-measured on f2c89cdaf. Its known-red entry (frontier_extended s123 200t) passed and is retired. Closing this ticket is rpg-planner's call.

## Test Summary

## Files Changed

## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20260917-XP-LEVEL-UP-THRESHOLD-VS-CORPUS-COMBAT-VOLUME: when pace is re-measured, run its own measurement again on the new fight volume before any XP or threshold change, scope a change only with a measured kill-to-level ratio, revisit the level's exclusion from true power, and say whether equipment and skill stagnation share the cause.
