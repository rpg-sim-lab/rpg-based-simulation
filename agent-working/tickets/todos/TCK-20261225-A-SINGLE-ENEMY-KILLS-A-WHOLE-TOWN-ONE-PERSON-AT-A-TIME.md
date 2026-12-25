---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME
phase: open
date: 2026-12-25
tags: [combat, cognition]
---

# TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME

## Title
A single enemy kills a whole town, one person at a time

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
files 6; src M; layers 2

## Request Summary
Owner decision #1093 8059082474 on the daily world review of 2026-12-25 (#1355, item 2): find out why hero_guild_routing loses its whole town in both runs, and whether the world is meant to be that harsh.

## Scope
1. After the daily batch that holds #1356 (and #1363 if it is in), read hero_guild_routing again and say whether the picture below still holds.
2. Trace one killing in the real kernel (seed 43, ticks 80 to 1200): for each townsperson within sight or cry reach of a fight, what it knew, which goal it had, and why it did not join or leave.
3. Say why the undead of the haunted battlefield are in the town on day 3 (first hits near tick 4980): do they follow a victim, or walk there by a goal.
4. Say how the killer keeps its hit points between the fights, and whether its level rises (its blows grow from 17-23 to 22-26 in seed 43).
5. Give the owner a short answer with a recommendation: a missing behaviour (then which ticket holds it), or the world's own strength (then the numbers to change).

## Out of Scope
- Changing the strength of the goblin warlord or the undead before the behaviour is understood (survival numbers are not tuned now, #1093 7883066824).
- The code for joint defence: TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK.

## Acceptance Criteria
- The five answers are written here with their run and tick numbers.
- Each cause points to an existing ticket or a new one.
- The owner has the answer through the lead.

## Related Tickets
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK (likely the main fix)
- TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT
- TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN
- TCK-20261128-MEASURE-UNDEAD-RISINGS-ON-A-CELL-THAT-HAS-A-RISING-SOURCE

## Related Docs
- docs/mechanics/02_combat_laws.md, docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine (tactical decision, danger reports), src/ai/goals

## Assumptions / Open Questions
- That joint defence is what is missing is an inference from the fight rows, not traced.
- Design question for the owner, only if behaviour does not explain it: may one leader-strength enemy be able to empty a town of 16.

## Durable state, lifecycle and clocks
None planned; an investigation.

## Problem
Nightly batch run 51674504298 on main d1641d699, cause records of seeds 42 and 43 (7,200 ticks), read 2026-12-25:
- **Seed 43:** one body, goblin 22 (the warlord by its strength; the record holds no role), killed 14 of the 16 townspeople between ticks 133 and 2947, one after the other. Eight more goblins and six undead were in the world; they killed one each or none.
- **Seed 42:** 14 of 16 were killed by three undead (28, 30, 31) between ticks 5064 and 6359, again one after the other; the other two died on day 1.
- **Alone:** in 15 of the 32 killings nobody else hit the killer within 60 ticks of the death; in the other 17 one or two did.
- **Little answer:** 6 of the 32 never struck back from the first hit on. The others landed up to 14 blows of mostly 2 to 8 damage against 13 to 26 received.
- **Slowly:** most fights last 45 to 80 ticks and end after 5 to 9 hits, so there is time for others to come.

## Approach
Reading first (scope 1), then one trace; no tuning.

## Revert Path
Nothing to revert; a document-only result.

## Implementation Notes
Seed 43, the people goblin 22 killed, from the cause record (attack rows only: it holds no position, goal, sight or flight). "Struck first" means the victim's blow came before goblin 22's first blow on them. "Other townspeople" are those who hit goblin 22 from 20 ticks before its first hit on the victim until the death.

| victim | 22's first hit | died | hits taken (damage each) | victim's hits on 22 (damage, total) | struck first | other townspeople hitting 22 then | hunger |
|---|---|---|---|---|---|---|---|
| 23 | 89 | 133 | 5 (23-23) | 3 (9) | yes | none | 7 |
| 24 | 199 | 243 | 5 (22-23) | 4 (20) | yes | none | 12 |
| 11 | 343 | 420 | 8 (17-17) | 8 (54) | yes | none | 21 |
| 9 | 278 | 431 | 8 (16-17) | 3 (24) | no | 11 | 22 |
| 4 | 187 | 442 | 6 (23-26) | 0 (0) | never struck | 9, 10, 11, 24 | 22 |
| 10 | 453 | 519 | 7 (20-20) | 5 (21) | yes | none | 26 |
| 2 | 609 | 653 | 5 (23-26) | 3 (8) | yes | none | 33 |
| 5 | 703 | 747 | 5 (24-26) | 7 (33) | yes | none | 37 |
| 3 | 758 | 802 | 5 (23-26) | 0 (0) | never struck | none | 40 |
| 25 | 1069 | 1174 | 6 (19-20) | 0 (0) | never struck | none | 15 |
| 7 | 987 | 2057 | 13 (20-26) | 1 (2) | no | none | 43 |
| 8 | 974 | 2200 | 11 (20-22) | 1 (4) | no | 7 | 50 |
| 1 | 664 | 2519 | 12 (22-44) | 0 (0) | never struck | 5, 7, 8 | 66 |
| 6 | 179 | 2947 | 9 (23-25) | 0 (0) | never struck | 2, 5, 7, 8, 9, 10, 11, 24 | 6 |

9 of the 14 hit goblin 22 and 6 hit it first. It took 253 damage over the run (175 from people) and lived; never more than two people hit it within 22 ticks of each other.

### Traces in the real kernel (hero_guild_routing, seed 43)

Main has moved since the batch: on the batch commit d1641d699 the replay gives the record's deaths exactly; on a later main (99cd80891) it does not (24 dies at tick 143, 23 at 198). The traces below name their commit.

**Why they open the fight, and lose it (d1641d699).**
- Numbers: goblin 22 has attack 24, defence 8, 120 hit points; a townsperson has attack 10, defence 0, 100 (9, 10 and 11: attack 12, defence 4). Damage is attack² / (attack + 2·defence + 1): 22 does 23 (17 on defence 4), a townsperson 3 to 5. Attributes are all 5, level 1, no equipment.
- 22 gains a level during a fight and is healed to full: tick 431, 33 to 129 hit points, attack 27.
- Six who opened the fight (23, 24, 11, 10, 2, 5) judged it stronger (band 2 against their own 1, cannot overcome) and still took the engage goal 1 to 9 tiles away, before any blow. The engage score is 40 + bravery × 40 + stamina and never asks whether the body can overcome. All 15 that targeted it while seeing it read "cannot overcome".

**Why neighbours stand beside it without striking (d1641d699 and main 7b7b0f1ea).**
The combat engagement posture, not the tactical strength check. Verdict against 22: win 0.33, death risk 0.6, "risk rejected". One band up is not above the avoid ratio and 0.6 is not above 0.7, so the posture is WATCH. An adjacent body not yet hit then holds (`HOLD`, `WATCH_HOSTILE`), and the action router withholds any attack it does decide on. No flight is weighed for a full-health body on those ticks.

| arm | ticks adjacent with the engage goal | decisions among them | HOLD / WATCH_HOSTILE | attacks withheld / let through |
|---|---|---|---|---|
| d1641d699 | 223 | 53 | 49 | 3 / 0 |
| main 7b7b0f1ea | 209 | 36 | 24 | 9 / 2 |

Body 8 stood so from tick 660 to 954 at full health (d1641d699).

**What scored brain PR 2 (a3b7133ed) changes.** It removes both the watch hold and the router's posture veto and lets the held intent decide, so the refusal itself changes, not only flight. With it 8 townspeople are dead by tick 1100 (batch commit 10, main 12) and the opening is the same. Its comparison rows: from 7 to 10 tiles danger is 0, so the strike bid (22 to 28) is the only proposal; on the first tick within 4 tiles of a near goblin the strike bid (35 to 45) is below keep-away (45) but the 15 head start for the held strike carries it; against an engaged or closing goblin (danger 180) flight usually wins.

**No way out, and how the fight goal is taken (PR 2 a3b7133ed).** Bodies 23 (tick 83) and 10 (tick 331) had goblin 22 next to them or closing and no retreat point, so flight bid 0. Placed at the same positions on the region-edge fix (#1373, 1efbbbe5d; it conflicts with PR 2, so no merged tree) they have one, at full chance. 9 and 10 both took the goal through the ordinary engage score, which asks whether striking beats keeping away: 10 at 3 tiles, where striking won only because flight was 0; 9 as an answer to a danger report, turned onto 22 at 7 tiles when there was no danger yet.

**Three causes, and the change that answers each.**

| cause | answered by |
|---|---|
| no way out: flight bids 0 beside the killer | #1373 |
| the fight is chosen from afar, where danger is 0 | the NEAR reading in PR 2's shared "worth engaging" question (also covers 9's report answer) |
| adjacent bodies stand still | PR 2 removes the watch hold and the router's posture veto |

Inference, not run: once a way out exists, flight beats these strikes. The one rerun of this scene on PR 2 with #1373 merged in confirms or refutes it, and records whether 9's running engagement ends.

Correction to the comparison rows read on PR 2: body 9 did not take the goal at tick 341, 1 tile away. It took it at tick 332, 7 tiles away; the row at 341 was its first brain decision with the goal.

**Not only this world.** Batch run 51674504298, 12 worlds, seeds 42 and 43, 7,200 ticks: one killer took 5 or more humans in 6 of the 12 worlds (9 of 24 runs): crowded_frontier 15 of 26, hero_guild_routing 14 of 16, generated_frontier_3_42 14 of 25, urban_political 11 of 33, frontier_extended 9 of 26, frontier_living_world 9 of 25.

## Test Summary

## Files Changed

## Completion Summary
