---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP

## Title
There is no free blow: leaving a fight is an ordinary step

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 30; src 250-500; layers 4

## Request Summary
Owner decision #1093 8178325408: the free blow (an extra blow at an enemy that walks away, which needs no readiness and costs none) is removed for every creature. "if we remove the free blow, keep everything as normal combat, treat opponent run away as it moving to any tile (like kiting)". Only normal blows by the readiness bar remain.

## Scope
1. A step away from an adjacent enemy draws no blow, for every kind, mode and action style. The strike path, its flag on updates and its entry points are removed.
2. The two rules built on it go: the hold of a step into a felt killing swing (2.204), and "no chance to get away" because of such a swing (2.202).
3. "I got away from X" is remembered and recorded for any body whose flight ended well (alive, and X no longer on it or coming for it), once per flight; today only an evasive body's dodged free blow writes it.
4. Bible chapters 2 and 4, the combat and tactical contracts, world rules, glossary, mechanism registry, one divergence.

## Out of Scope
- The chance to get away reading paces: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN, right after the walking clock.
- A pause of the striker's own next step after a blow (not decided by the owner).
- The rule that a body beside its enemy leaves only by a decision (2.202's hold of the tile): it stays.

## Acceptance Criteria
- [x] In the real kernel, a wolf and a second kind that leave an adjacent enemy lose no health by the step itself; on the old code the same scene shows the blow.
- [x] A body that stays or is caught is still struck by normal blows at full readiness, and no faster than one blow per filled bar over a chase.
- [x] Readiness never goes below zero and a blow with less than a full bar stays illegal for everybody.
- [x] No code, flag or reason code of the free blow is left; the readiness bypass that the target choice needs keeps a name of its own.
- [x] A flight that ended well writes one memory and one event about each body it fled; a body that was caught writes none.

## Related Tickets
- TCK-20261225-A-BODY-THAT-NEVER-LEFT-ITS-TILE-PAYS-FREE-SWINGS (its defect disappears with the free blow; closes with this one)
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (lands after this)
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN

## Related Docs
- docs/mechanics/02_combat_laws.md, docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md (2.202, 2.204; new 2.343)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP/

## Related Code Areas
src/engine/movement.py, src/engine/combat.py, src/engine/legality.py, src/engine/decision/decide.py, src/engine/tactical_hold.py, src/observability/

## Assumptions / Open Questions
None open. Until the paces ticket lands, a body one blow from death counts flight at its ordinary chance, less what each hit taken since it fled takes off.

## Durable state, lifecycle and clocks
None added. The flag on the combat update and the reason code are removed; neither is in the saved form.

## Problem
A step beside an enemy cost a blow that needed no readiness, so a pursuer struck far more often than in a fight, and several rules existed only to avoid it.

## Approach
Remove the strike and what was built on it; keep the memory and the event of a flight, tied to the flight itself.

## Revert Path
Revert the commit; no saved form changes.

## Implementation Notes

- The free blow, its update flag, its entry points and the felt-lethal hold are removed. `resolve_multi_attack` had no production caller left and is removed with them. The `felt_swing` module is gone.
- The readiness bypass of the legality check keeps one name of its own, `ignore_readiness`, for the two readers that need it.
- A flight that ended well is written by the brain (`decision/flight_end.py`, attached by a decorator so the brain method does not grow). Only a held FLEE counts as a flight. A new KEEP_AWAY counts as not naming, and the danger reading decides per body. A STRIKE naming the body means fighting again.
- The movement phase writes neither the learning nor the escape record.
- The parity ledger is not edited (milestone rule). Four of its entries name deleted test files.
- Repair after review: the escape record is one property, `combat_escape`, holding the tick and the fled ids, so it is never equal to the stored one and compaction cannot drop a later escape (`combat_escape_evaded_ids` is gone). `hit_attackers_set` / `hit_damages_set` are removed with their readers: nobody wrote them.
- The two kinds of the chase and leaving scene are compiled bodies with their own values; only health is raised. The chased body walks a few tiles and stops, so at least two blows do not depend on which kind is faster.
- Already stated by other tests, so not rewritten: a fighter below a full bar holds between blows (`test_anti_stalemate.py`, `test_blow_choice.py`, the CONFLICT-04 holding scene); an equal hostile it does not feel gives keeping its distance (`test_pressure_perception_consumers.py`, row "equal").

## Test Summary

Host checks: 11,307 passed and 14 failed on the first full run, type check clean; the fourteen were repaired as below and run again (on the merged head 979 passed and the one scene still being staged then passed, 5 of 5). Old code under the same scene: both rows of the plain step fail by the blow, as they should; the getting-away test fails too.

Repairs of the tests, none in the source:
- The scene: the arena's ground hurt the human (made harmless); the stand-in brain kept walking while its bar refilled, now it stands beside its target as the real one does; the chase is longer, and the claim is sharper: no blow before the bar is full again. The right to strike lapses 21 ticks after the last hit when nothing else gives one: in the step row the pursuer has just hit, in the chase its reason is taken as given.
- The hit merchant that strikes back now has two thirds of its health. Under half it already ran from a wolf; at one blow from death it used to strike only because the free blow took its way out.
- The CONFLICT-04 holding control allows natural healing; the timid pair's bound follows the new flights; one importer list names the flight-end module; one event helper gives an empty property list; the batch-metrics test runs 300 ticks instead of 150, since the first quest payment came later; one generated view was generated again.
- `test_a_real_birth_produces_...` waits for a birth by chance and is a known red of main.

Deleted tests, each with why its subject is gone or where it is tested now:

- `test_flight_weighs_free_swing_through_kernel.py` and `test_a_body_does_not_walk_a_stored_target_through_kernel.py` (whole files): the withheld flight and the held step are gone.
- `test_felt_lethal_free_swing_step.py` (whole file): the held step is gone; that the step is taken is in the ticket's scene and the movement tests.
- `test_opportunity_hit_resolves_on_the_sliding_hp.py` (whole file): the blow by the step is gone. Kept in `test_mid_tick_hits_and_the_step.py`: two hits lethal only together (one death, one corpse, one reward), never zero hp alive, a lethal hit takes no step. The dead-striker rows were about the blow by the step.
- `test_group_hit_records_every_attacker.py` (whole file): there is no group blow and no felt swing. The hazard leaving the last attackers alone and a later hit replacing them are in `test_last_hit_damage.py`.
- `test_flight_weighs_free_swing.py` (whole file): the withheld flight is gone. The hit merchant striking back moved to `test_no_strike_on_sight_and_the_lethal_blow.py`; holding between blows and keeping distance are in the tests named above.
- `test_a_body_that_may_not_step_holds_its_tile.py`, `test_a_body_that_takes_no_step_is_not_struck_for_stepping`: its control was hurt only by the free blow. That a blocked body stays on its tile is asserted in the gives-up row.
- `test_no_strike_on_sight_and_the_lethal_blow.py`, "with no chance to get away it strikes" row: its premise was the free blow.
- `test_movement_spatial_regression.py`: `test_retreat_evasion_skips_oa`, `test_normal_move_triggers_oa` (now one row per mode and style: no blow, no escape); the three `test_evasive_retreat_*` learning tests (now `test_a_flight_that_ended_well.py`: record with the flag off, learning, another cognition write in the same tick).
- `test_tactical_movement.py`: the opportunity-attack egress, lethal-reward, hero-defeat, evasive-skip and two habit-bias movement tests: the step strikes nobody and the movement code no longer reads the action style.
- `test_event_shapers.py`: the opportunity trigger reason and the three caught-fleeing tests: both are removed.
- `test_combat_matrix.py` multi-attacker kill reward and `test_kill_xp_sites.py` multi-attack kill: the multi-attack entry point is gone; kill rewards stay tested on the single attack.
- `test_last_hit_damage.py`, evasive-flight predicate rows: the predicate is gone.
- `test_combat_target_legality.py` multi-attack filtering and `test_direct_combat_outcomes.py` opportunity outcome: their entry points are gone; replaced by plain-attack refusals (too far, below a full bar).

The online checks found one more: in the world without a town the hurt human now gets away from the goblin, takes a walk to the guild hall and gives it up for a rest. For one tick the goal is the new one and the walk target still the hall. The test allowed a walk to a former town tile only as the current goal's target; it now also allows the target of the goal held one tick before. A walk that belongs to no goal still fails it.

## Files Changed

Source: movement and its pipeline phase, combat, legality, the combat update model, decide and decision bids, enums, the new flight-end module, tactical, hit events and the combat shaper; comment edits elsewhere. Removed: felt swing. Tests and documents as in the branch diff.

## Completion Summary

Stepping away from an adjacent enemy is an ordinary step for every body; a flight that ends well is remembered and recorded once. TCK-20261225-A-BODY-THAT-NEVER-LEFT-ITS-TILE-PAYS-FREE-SWINGS closes with it: its defect was the free blow itself.
