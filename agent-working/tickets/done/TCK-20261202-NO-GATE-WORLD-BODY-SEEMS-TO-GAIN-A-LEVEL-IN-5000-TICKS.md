---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS
phase: done
date: 2026-12-02
tags: []
---

# TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS

## Title
No gate-world body seems to gain a level in 5000 ticks, though XP flows

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-12-02, from rpg-designer's read of the XP-refill own job (drafts/rpg-designer-xp-refill-full-run-read-and-owner-ask.md 671eb043; executed by lane C under S9 #1045 7335558017, reader /mnt/data2/rpg-measure/refill_kit/full/reader.out 30633b3b; 3 gate worlds, s42, 5000 ticks, main 8402940ff).
- levelup_refill was 0 in all 6 runs (base and fix, 3 worlds). On main a real level rise always refills (apply.py, the level-rise branch), so most likely no living body gained a level in 5000 ticks, while level_set is present 15-30 times per world (XP is gained).
- The count to confirm it: a final-state histogram of identity.evolution_level per kind, per world, plus the XP-to-next-level gap of the top bodies.

## Scope
1. Confirm by one read-only count under its own S9. Nothing is inferred from the own job's counters alone.
2. If confirmed: rpg-designer reads the cause, and it becomes a fix ticket or an owner question (RPG core: levelling, rest and fatigue).

## Out of Scope
- Balance values without the owner.

## Acceptance Criteria
- The count is executed and recorded, and a cause or an owner question follows.

## Related Tickets
- TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA (where it was seen)
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/refill_kit/full/

## Related Code Areas
- src/engine/evolution.py, src/engine/apply.py, src/ai/goals (rest and sleep choice)

## Assumptions / Open Questions
- Not confirmed: it is read from own-job counters that weren't built for this question.

## Durable state, lifecycle and clocks
- To be stated at plan time.

## Problem
A core RPG loop may not be reached in the gate worlds.

## Approach
Count first, then read the cause.

## Revert Path
No code yet.

## Implementation Notes
**Read of the daily batches, 2026-12-25 (no run): not readable from the batch.** Runs 51674504298 (main d1641d699) and 51570909385 (bfb9d6e15) keep cause records (header, body, attack, death, meal, hunger, line, loot, refusal and food rows) and per-run metrics. No level, XP or final level is in either, and the review record (#1327) is newer than both and holds none. Missing: the level on the body row, a row on each level change and the XP source. This ticket waits for the first batch that holds them (TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL-AND-WHERE-ITS-XP-CAME-FROM).
- 2026-12-03, trace v2's level reads, executed by lane A on a fresh archive of main 848448ed3 (S9 #1045 7341377485; recorded 7365239965; result bb30e3f3). These are reads before each tick, plus one after the last tick. 0 level rises in crowded_frontier s46 (38 bodies) and frontier_living_world s45 (65 bodies); every body stays at level 1 to t5000. Alive at the end: 6 (orc 5, human 1) and 22 (spider 10, wolf 5, undead 4, human 3). Limits: two cells of 15; a level change counts falls too; the histogram covers only bodies still in state.
  - Next: v3 adds evolution_points and kills per body, over all 15 gate cells on a fresh archive, with its own S9. It is meant to separate "no XP is gained" from "XP is gained but stays under the 100 needed for level 2".
- 2026-12-03, trace v3 over all 15 gate cells, executed by lane A on a fresh archive of 848448ed3. S9 #1045 7365286868, tabulation S9 7366674785, result recorded 7366717526. Result fd37d669 (recorded bytes 7991dfab), tabulation 29d9faf8.
  - Totals: 671 bodies, 3 level rises, 341 points changes, 377 kills credited and 47 unattributed. All 3 rises are the crowded_frontier goblin leader e30, 1 -> 2, in s43 t2000, s44 t2030 and s45 t1171; it reached 90 in s42 and 80 in s46 without rising.
  - Alive at t5000: 199 of 247 bodies (80.6%) have 0 points, and none has 100+. Points changes trail kills credited by 0-8 per cell.
  - Source read (inspected, rpg-planner, git grep): kill XP is victim level x10 (or x xp_multiplier) in src/engine/combat.py, and ch01 gives XP_Required = int(100 * level^1.5). So level 2 takes about 10 level-1 kills, and no non-kill grant was found. leveling.py and evolution.py also set evolution_points_delta; whether those are only the apply and level-up paths is for rpg-designer to confirm.
  - Reading: this is the XP design (kills only) against the gate's kill rate, not a defect. The levelling-design options go to rpg-designer, and any XP-rule or curve change is an owner ask through the lead.
  - Related fact (inspected): frontier_living_world s42, s44 and s46 wrote no decision_trace.jsonl. DecisionTraceWriter opens the file only on the first adventure-route trace ("no eligible heroes" means no file). So in 3 of 5 frontier seeds no body had an adventure route scored in 5000 ticks.

## Test Summary

## Files Changed

## Completion Summary
Closed on 2026-12-28 without a further build (rpg-planner). Counted: 3 rises in 671 bodies, cause named. Repaired by TCK-20261204-FIGHT-XP-CARRIES-LEVELLING; levels show through TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL (both done). Left over: Nothing. Pace has its own ticket, TCK-20261204-RESUME-THE-LEVELLING-PACE-..., held until part 7. No code was written and no test was run for this closing.

## Disposition
SUPERSEDED

## Disposition Rationale
Repaired by TCK-20261204-FIGHT-XP-CARRIES-LEVELLING; the pace has its own ticket. Details in the Completion Summary. Tickets and code read on main 2ce92d372; nothing was run.
