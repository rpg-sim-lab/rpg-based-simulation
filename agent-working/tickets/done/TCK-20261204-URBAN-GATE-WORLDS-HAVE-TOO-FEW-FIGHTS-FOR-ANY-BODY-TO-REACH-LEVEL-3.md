---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3
phase: done
date: 2026-12-04
tags: [progression]
---

# TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3

## Title
Urban gate worlds have too few fights for any body to reach level 3 in a run

## Status
DONE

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
In every levelling round, urban_political's active fighters survive only 3-4 fights, and fighting is an opening burst that is over by about t600. So no urban body reaches level 3, and B2 fails 0/5 on urban.

## Approach
A read-only investigation in three executed steps, each with its own S9 on #1045:
1. the i1 cell timeline;
2. a per-tick bandit spy on the two cells where a bandit survived, determinism-guarded against i1;
3. an offline read of the spy output.
The result is a known limit in docs/engine/known_limitations.md §1.6 and options for the designer and owner. No src, data or test change.

## Revert Path
Revert the PR: it changes only docs/engine/known_limitations.md (§1.6), the ticket and its stored artifacts, REGISTRY and monitoring records.

## Implementation Notes
This was an investigation only: no src, data or test change. It ran in three steps, each with its own S9 on #1045, run by lane B:
- **Step A:** a read-only read of the i1 cell JSONs (kit evidence/urban-fights-kit 287782d96; S9 7405761675).
- **Step B:** a per-tick bandit spy on urban s43 and s45, through the gate's build path on a fresh archive of af27dfe22, whose src and data equal i1's 8ffc250c2 (kit 5ab33c28e; S9 7405868033).
- **Reader:** its offline reader (kit 4e9ba16f0; S9 7407632539).
The kits stay on evidence/urban-fights-kit. Details are in stored_artifacts/<ticket>/investigation.md and plan.md.

## Test Summary
No behaviour change, so no test was added or changed. Evidence, all executed and cited by sha:
- /mnt/data2/rpg-measure/urbanfights/i1_timeline.out, d4ce1412;
- the spy JSONs, with `i1_guard_all_match=True` in both cells;
- /mnt/data2/rpg-measure/urbanfights/spy_read.out, b1fe04a1.

## Files Changed
- docs/engine/known_limitations.md: §1.6, gate worlds' fight supply (known limit).
- This ticket and its stored artifacts (investigation.md, plan.md, test_plan.md).
- docs/REGISTRY.yaml (regenerated).
- agent-working/agent-monitoring (closure records).

## Completion Summary
**Cause (AC1, executed):**
- **H1, all 5 urban cells:** urban_political's only hostiles are the 4 bandit_company scouts, and nothing replaces them: no creature module, lair, calamity or arrival rule. The world-clock and camp raids are retired (divergence 2.64, owner D70).
  - Most bandits walk into hometown and die there by about t600.
  - s42, s44 and s46 have 0 blows at or after t1200.
- **H2 as separation, s43 and s45:** a bandit that stays on bandit_road after its first skirmish is never met again.
  - It sits at about (70, 50), 44-72 tiles from every other body, with no target-seeking goal.
  - No body comes within 20 tiles after about t250.
  - Perception, legality and permission never refused a fight.
- **H3 (town-on-town fights) is absent.**
- **Side finding:** the road's only town-side bodies, the caravan guards, are gone by t5. Filed as TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION.

**Options (AC2):** O1-O5 in plan.md, each labelled bar, world-data or behaviour change.

**Owner's order** (#1045 7407915414, "(a) Yes, this order"):
1. fix the caravan guards first, then re-measure urban;
2. if urban still goes quiet, road motives (TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET);
3. replenishment later (TCK-20261204-BANDITS-RETURN-THROUGH-THEIR-OWN-ORIGINS);
4. not more initial bandits.

Urban is information only in the levelling bands until a fix lands. The known limit is in docs/engine/known_limitations.md §1.6.

