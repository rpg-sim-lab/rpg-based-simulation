---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN
phase: done
date: 2026-11-22
tags: []
---

# TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN

## Title
Step B of the goblin-30 fix: an attacked subject chooses to fight back when its flight fails or it judges it can win (AGENCY-07 amendment "when to fight back")

## Status
DONE

## Disposition
SUPERSEDED

## Disposition Rationale
PR #1394 builds what this ticket asked for, for every body and not only for one that already flees: one comparison weighs flight against the strike, hits taken in flight lower the chance to get away, and bravery and the power judgement enter the strike.

Orderings of scope 4: cornered fights (walled-in scenario); caught again and again turns after the fourth or fifth counted hit (unit tables for a guard and for a foe two bands stronger); a body that can win strikes back (one row: a guard bitten by a weaker goblin, bravery 0.55); a body that cannot win keeps fleeing while flight works (rows for one to three hits, one bravery); against an equal opponent in a fight it chose, bravery decides (0.5 flees, 0.9 strikes). Not shown: an equal opponent it did not choose, the 2 pairs x 3 seeds matrix, any ordering over the whole bravery range, and the report rows of scope 6. The multi-seed and v1-comparison criteria are dropped: #1093 8024911069 moved whole-run evidence to the daily batch on main.

Owner approval to close with the scored brain: #1093 8067514804 (2026-12-25). Checked by rpg-planner against main 19770e06f by reading source and tests; nothing was run for this check.

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
ORDER (rpg-designer, 2026-11-22): Step A → decision-62 slice 1 (TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS) → this ticket → TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM.
Owner point 4 (#715 7076062275), with its wording approved as the AGENCY-07 amendment "when to fight back" (#715 7076096298). The owner's order is to measure it as its own step after Step A (#715, "fix 1-3 first, point 4 as separate step").
BLOCKED on TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS: a prey can't fight back while its strike is illegal. Also after Step A, TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT.

## Scope
**Re-scoped 2026-12-22 (rpg-planner, on rpg-designer's answers; the text under "Superseded scope" is history).** Reasons: item 7 and its `fight_disposition` moved to P5 (#1093 7836541049), and actions are weighed with no per-case conditions (7651336050).

BLOCKED on TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (Step A): land it, or show by a trace on current main that its defect is gone. A flight pulled back to a finished goal looks like "caught again".

1. One pure weighing function at `flight_weighs_free_swing` (src/engine/tactical_flight_guard.py) compares fleeing with fighting for a body that already proposes a flight and was hit by that attacker within ATTACKED_RECENTLY_WINDOW_TICKS. It returns both values and their terms, which go into the reflex trace. It never starts a flight or a first strike.
   - flee = fear (wound, panic, safety pressure, being outmatched) x flight prospect in [0,1]. The prospect falls with hits taken in flight and with a pursuer that keeps up; it is 0 with no retreat tile.
   - fight = resolve (bravery, stamina) x win prospect (`judge_power`, the only power reading).
   - Every weight is in data. A small margin favours what the body is already doing.
2. The unweighed holds go through the same function: own-tile holds (panic, safety, FLEE_THREAT with no route) and the LOW_HP no-route hold in tactical.py.
3. Hits taken in flight are a typed count on `FightOpponent`, added when the defender is struck while fleeing; it ends with the fight. RETREAT mode alone does not mean fleeing (kiting uses it). architecture-reviewer checks the record at plan stage.
4. Orderings, load-checked or tested over the whole bravery range:
   a. cornered, attacked, strike legal: it fights;
   b. it cannot win and the flight works: it keeps fleeing, whatever its bravery;
   c. it can win and is healthy: it fights (a bad wound may still tip it to flee);
   d. in between, bravery decides how many hits it takes; average bravery turns at about 3.
5. Tests, 2 property-chosen pairs x 3 seeds, each with a failing control: B0 (legal strike); B1 cornered, B2 can win, B4 caught repeatedly: a strike or held swing at the attacker within 3 decisions; B3 outmatched with an escape: no turn over the whole scene; B5a an unattacked body never strikes because of this change; B5c changing only the kind label changes nothing; B7 `judge_power` is the only power reading (stub control).
6. Measure on main after Step A, same worlds and seeds. Pre-registered direction: episodes of 3 or more hits from one attacker with neither a strike back nor an escape must fall. Report without a gate: human deaths by killer, split into turned and never turned; damage by victims who turned; attacker deaths; kills per repeat killer.
7. AGENCY-07 evidence, Bible, divergence and parity. The PR body says that until P5 no kind always flees, so a cornered hare may turn. The kit counts those fights per kind (lead-planner-u24, 2026-12-22, after telling the owner).

Moved out: the ALWAYS_FLEES arms and B5b (first strikes) to TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS; B6 to TCK-20261222-A-BODY-STOPS-FEARING-AN-ATTACKER-THAT-MAY-NO-LONGER-STRIKE-IT.

### Superseded scope (2026-11-22)
1. The decision layer weighs fighting back against fleeing for a subject under attack. It fights when its flight is failing (cornered, outpaced, or caught again and again) or when its own appraisal says it can win (the CONFLICT-03 appraisal). Kind-neutral; any threshold goes in data.
2. RE-SCOPED 2026-11-22 after the owner's directions (#715 7078469868: ONE power-judgement component; fight dispositions declared per kind), from rpg-designer's text.
   - THE SEAM: `judge_power(observer, other, state) -> PowerJudgement`, typed {can_overcome: bool, basis: OBSERVED | REMEMBERED | DEFAULT, confidence: float}.
     - It lives in the perception layer, next to OpponentPerceptionService (src/domains/combat_engagement/perception.py).
     - v1 MAY delegate to the existing can_overcome judgement (basis DEFAULT, disclosed). Later versions use OpponentPerceptionService's observation and memory without callers changing.
     - Step B's can_win reads ONLY this seam. A source test asserts no inline power comparison in Step B's code, listing the two known bypasses (CONFLICT-03's PREDATION/WARY can_overcome; tactical_threat.py:93-94 apparent_power) as the allowed exceptions until TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM lands.
     - Those two do NOT move here: moving them is hash-moving and has its own ticket.
   - WAYS OF FIGHTING: read from the kind's DECLARED fight_disposition (decision 62's slice 1, a dependency; Step B does not introduce the declaration). Values: ALWAYS_FLEES, FIGHTS_BACK (the visible default), STRIKES_FIRST_IF_CAN_WIN. AGGRESSIVE and GUARDS/TERRITORIAL are later decision-62 slices and don't exist in Step B's code.
   - INVARIANTS: N = 2 property-chosen pairs × 3 seeds, all must hold, each with a failing control. Every fixture DECLARES its disposition.
     - B0 PERMISSION: a prey's strike on its predator between the predator's blows is LEGAL (PR #992); it's a fact about the pair, never about disposition.
     - B1 CORNERED, under attack, no legal retreat tile: FIGHTS_BACK and STRIKES_FIRST_IF_CAN_WIN strike back within 1 decision; ALWAYS_FLEES does not strike (it keeps trying to flee, or holds).
     - B2 CAN WIN, under attack: FIGHTS_BACK and STRIKES_FIRST fight back and do not flee; ALWAYS_FLEES flees.
     - B3 OUTMATCHED WITH AN ESCAPE: every disposition flees and does not turn while flight succeeds.
     - B4 CAUGHT AGAIN AND AGAIN (3 hits in flight; 3 in data if adopted): FIGHTS_BACK and STRIKES_FIRST turn within 1 decision; ALWAYS_FLEES keeps fleeing.
     - B5 FIRST STRIKE, not attacked, over a full scheduler tick + 50t through the real kernel (lead-planner-u24, #715 7076325384):
       - B5a: can_win false: no disposition strikes first;
       - B5b: can_win true: STRIKES_FIRST_IF_CAN_WIN strikes first within 2 decisions; FIGHTS_BACK and ALWAYS_FLEES never do;
       - B5c: identical properties AND an identical declared disposition give identical choices; changing only the kind label changes nothing.
     - B6 NO STALE FEAR (from #992's test_9): when no basis remains for either party to strike (no faction verdict, no PREDATION, no recent hit), the flight guard does not hold the subject. The guard's free-swing fear (felt_lethal_attacker, src/engine/felt_swing.py:16-38) counts an attacker only if it may legally strike the subject NOW, by the same attack_allowed. This flips #992's test_9, which is a further owner ask at that point.
     - B7 ONE SEAM: can_win is read only through judge_power. Control: a stub seam returning the opposite flips B5b's outcome.
   - THE CATALOG TEXT: the third AGENCY-07 amendment. The owner approved a first version (7078442937). rpg-designer then revised it for declared ways of fighting ("If its kind's declared way of fighting allows a first strike, …"), and that revision is APPROVED by the owner word for word (ask 7078497229, answer 7078502579; it replaces 7078442937's text). It lands with the catalog-text ticket.
3. AGENCY-07 amendment evidence updated to SUPPORTED; Bible, divergence and parity.
4. A re-trace for points 5 and 6 on top of Step A (R7 and R6), with its own S9.

## Out of Scope
- Permission (the dependency ticket) and Step A's flight hold.

## Acceptance Criteria
1. The seven tests of scope 5 hold in all 6 cases, and each fails on its control.
2. The orderings of scope 4 hold over the whole bravery range.
3. The pre-registered direction and the report rows of scope 6 are in the PR body.
4. Docs updated; hash change disclosed.

## Related Tickets
- TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS (depends on)
- TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (Step A, depends on)
- TCK-20261122-A-FLEEING-SUBJECT-KEEPS-FLEEING-AND-AN-ATTACKED-ONE-WEIGHS-FIGHTING-BACK (the rules text)
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS (takes the ALWAYS_FLEES arms and B5b; no longer a dependency)
- TCK-20261021-FLIGHT-OSCILLATION-COUNTS-NO-DECISION-TICKS-AND-A-CORNERED-SUBJECT-HOLDS (its case (b): a cornered body fights if its strike is legal, else holds)
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (merge one at a time, measure the second on the first)
- TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM (follow-up: routes the two known bypasses)

## Related Docs
- docs/world_rules/knowledge-agency/agency-decision.md AGENCY-07 amendment "when to fight back"
- docs/world_rules/capability-progression/conflict-combat.md CONFLICT-03

## Related Stored Artifacts
- /mnt/data2/rpg-measure/o3prime_stage2_83a752cd_designer_read/read_notes.txt

## Related Code Areas
- src/engine/tactical.py, src/engine/tactical_flight_guard.py, src/engine/tactical_threat.py, the appraisal

## Assumptions / Open Questions
- How "flight is failing" is detected is engineering, ruled by rpg-designer at plan time.

## Durable state, lifecycle and clocks
A typed count of hits taken in flight on `FightOpponent`: added when the defender is struck while fleeing, ended with the fight.

## Implementation Notes
- Evidence, 2026-12-22 (found by TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL, head f4f458a09): a struck subject whose posture gate rejects the risk stands and neither strikes nor flees.
  - Staging: real kernel, 20 ticks, a human of town_council (hp 92 of 100, a hit record of 8 one tick old) beside an adjacent lizardfolk of even power. Only the human's bravery differs.
  - Bravery 0.0: posture `watch`. The tactical pass emits ATTACK at ticks 109 and 119; `ActionRouter._posture_withholds` (`src/engine/domain/action_router.py:149`, returned at line 114) withholds both as ACTION_WITHHELD_BY_POSTURE and the task is emptied in the same tick. No flight in 20 ticks.
  - Bravery 0.5: posture `probe`, the ATTACK lands at tick 109 (lizardfolk hp 100 to 96).
  - So a decision to fight back in the tactical pass is not enough: this ticket must also decide what the posture gate does with it, or a withheld body needs a flight.
  - By hand arithmetic, not run: at even bands with no greed and no grudge the gate accepts from bravery of about 0.39 to 0.44; one band weaker, about 0.78 to 0.83.
  - Compiled bravery in one world and one seed (`swamp_border_world`, 42): eight workers 0.102 to 0.837. How often this happens in play is not measured.

## Test Summary

## Files Changed
none of its own (built by PR #1394).

## Completion Summary
Closed as superseded by TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (PR #1394), 2026-12-26; see Disposition Rationale.

## Closes With
Closes with TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, with scored brain PR 2, approved #1093 8067514804.
