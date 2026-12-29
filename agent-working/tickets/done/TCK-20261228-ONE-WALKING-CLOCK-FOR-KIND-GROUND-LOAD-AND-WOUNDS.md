---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS
phase: done
date: 2026-12-28
tags: []
---

# TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS

## Title
Kind, ground, load and wounds give one number: the ticks for one tile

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
files 18; src 120-300; layers 3

## Request Summary
Part 4b of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, M2, rule 2, and the load line of the formulas.

## Scope
1. One function gives the ticks for a tile. Unused parts of a tick are kept, so 1.25 is really 1.25.
2. Walking, ticks a tile: wolf, small plant eater, dragonkin 1; human, elf, goblin, lizardfolk, spider, spirit 1.25; orc, dwarf 1.5; undead, troll 1.75; slime 2.
3. Load: (50 + 3 per strength above 5) x size (0.7, 1, 1.6); free up to a quarter, then evenly slower, 1.4 times when full. It counts what is worn, held and in the bag. Today's guard carries 11 and is not slowed; 1.5 is for iron armour, a later row (correction by rpg-designer, 2026-12-28).
4. The five weights by sort of thing move from code to data.
5. A tile wanted by two goes to the one who started towards it first.

## Out of Scope
Running and breath (4c); carrying limits; weights per single item.

## Acceptance Criteria
- [x] A wolf, a troll and two people, one of them carrying 40, walk one road; each arrives by the time of its row, and the loaded one after the other.
- [x] Travel, hunger and finished work are read once before and once after and stand in the PR body; balance is not the aim.
- [x] A kind with no row fails loudly at load.
- [x] Real kernel, default flags, two kinds or more, a final result and a control.
- [x] Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- [x] Its content covers every kind in the daily worlds, or one line says why a kind has none.
- [x] The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261225-A-HUNTER-WHOSE-QUARRY-TAKES-ITS-STEP-MOVES-OUT-OF-CONTACT
- TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/engine/kernel.md

## Related Stored Artifacts
plan, investigation and test plan of this ticket

## Related Code Areas
the movement phase and its readiness; data/content/living/species.yaml

## Assumptions / Open Questions
Every ordinary journey becomes longer: disclosed on the page.

## Durable state, lifecycle and clocks
The kept part of a tick is durable: it needs a typed place, a reset rule and the state digest. Design-fit review on the plan.

## Problem
Nearly everybody walks at one pace, and load has no effect.

## Approach
One calculated number with one reader per use; no second speed field.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
All four runs are committed: the clock (decisions 1 to 5), what reads it (6 and 7), the tile (8 and 9), then the scene and words. Deviations: plan.md, "Changes while building run 1", "run 2" and "run 3".

Run 4:
- Scene: every walker holds its walk as the hurt-body scene does (an `ENTITY_MOVE` task with a stored, gated `WANDER` target far past the line it is timed at), on its own row 40 tiles from the next.
- The contested-tile row has no kind-neutral control; each way round of the ids is the control.
- Written without a run: the scene's expected ticks are worked out from the plan's rows.
- Existing scenes read for walk counts. Expected to move, not changed (no row explains a new number without a run):
  - `test_entity_target_navigation_tracks_live_position_through_kernel.py`, the undead chasing the human: the undead takes 1.75 and the human 1.25, so the gap limit of 3 tiles is likely broken. Its docstring line "all bodies move one tile a tick" is no longer true.
  - `test_fleeing_body_decides_again_when_its_leg_ends.py`: the human takes 1.25 a tile, so fewer legs may fit 80 ticks; the wolf now outpaces the plant eater, so it may be caught before 3 legs.
  - Read and expected to hold: the hurt-body pace scene, the hunter whose quarry walks off, the chaser stepping round a body.
  - Not read line by line; the queued job runs them all.
- Bible chapters 01 to 04, the attribute contract and divergence 2.336 are written. `mechanisms.yaml`: the `movement` note names the scene; no summary of `movement`, `action_pacing_readiness` or `readiness_speed_scaling` was untrue, and no verdict or date changed. No pin moved.

Run 3:
- A refused step (`occupancy._without_the_step`) keeps position, step time, move stamps, region, last position and the back-and-forth count, gets its own stamina charge back and has waited one tick more.
- `NavigationUpdate.step_stamina_paid` is not saved and not in the state hash: it is a field of the update, not of `NavigationComponent`, and `NavigationPatch.apply` never reads it. Replay chunks record every update field, so their update payloads carry it (read in the code, not run).
- A contested tile: `walking_clock.claim_order_key`, used by the routing order (`movement._in_claim_order`, the update keeps its key order) and by the occupancy phase's leftover claims.
- No existing test expectation was changed.

Run 2:
- The small plant eater walks 1.25.
- `is_walking` (`src/core/navigation_component.py`), read by `perception_signals` (noise, vibration) and `tactical_approach` (quarry motion).
- Estimates are in ticks (`need_pull.TICKS_PER_TILE` is gone). Where each number is multiplied by `own_pace`, once:
  - `scorers.SleepScorer` (bed, rest tile) and `scorers.EatScorer` (inn): `scorers._travel_ticks`, into `sleep_pull` / `hunger_pull`.
  - `scorers._hunger_without_open_way`: `step_travel_ticks(..., own_pace(entity), ...)`, into `hunger_pull`; the shift's ticks are added unmultiplied.
  - `work_shift.shift_survivable`: `step_travel_ticks(..., own_pace(entity), ...)`; the result is used as it is.
  - `tactical_rest.rest_in_place_update`: tiles x `own_pace`, into `arrival_fraction`.
  - `decision/decide.py`: `hunger_pull` with 0 travel, nothing to multiply.
- An estimate now sums the bag's weight once (through `own_pace`), at decision time.
- Changed test expectations, `test_earn_shift.py` (a human takes 1.25): boundary pin walk and onward 20 to 16, so 16 x 1.25 + 200 + 16 x 1.25 = 240 ticks as before; whole-step pull 10 + 200 + 10 to 12.5 + 200 + 12.5, walk only 10 to 12.5. `test_species_kind_words.py`: plant eater 1.0 to 1.25.
- Tuning literal rows for `TICKS_PER_TILE` removed; `mechanisms.yaml` cites `step_travel_ticks`.
- Not changed: `docs/mechanics/04_strategic_cognition.md` (SURV-07 paragraph) still says "walking tiles"; run 4's words. `observed_acts.py` and `errand.py` also date a body's last step; the plan names only the two windows above.

Run 1:
- `src/engine/walking_clock.py`: `step_ticks` / `own_pace` / `load_factor`; `body_states.step_cost` is gone, `held_pace` replaces it.
- Data: species `walk_ticks` (replaces `speed`), `movement/walking_settings.yaml`, `world/item_sort_weights.yaml`.
- `move_cost` is derived as the plain 10. The field stays in the saved form and is to be removed with the next change of that form (nothing filed; the planner files it).
- Changed test expectations, each by plan decision 5 (the gate is 10 whatever agility or gear): `test_rpg_math` 9.0, 12.0, 19.0 to 10.0; `test_rpg_advancement` 9.5, 11.9 to 10.0. No walk-tick count was changed.
- Unbound-files pin 294 to 295 (after main came in) (`src/content/walking_settings.py`).
- Temp catalogs in three tests gained the sort-weight record.
- Content fingerprint moves (two new records, species rows); no hash was re-pinned.

### Seventeen existing scenes at the new pace (rpg-planner, 2026-12-29)
Every one was read tick by tick on the old and the new code.
- **One real fault, repaired.** A body searching a told region walked round a wall through a tile outside the region and was sent back to the region's centre each time; it went in and out until it gave up (120 of 200 ticks counted at tick 800). Once its look there has begun, it now keeps the cell it was going to. A tick outside still counts nothing. The give-up time is unchanged.
- **Staged anew, no expectation weakened**: scenes that took one pace for granted (a tile two bodies want, a guard at rest inside its reach, a chase of equals where the quarry is now the quicker or the slower kind, a foe met on the way one tile earlier, a raider who sets out within 25 ticks, a hungry body whose food is now a longer walk away, a holder one bite of the wolf had injured).
- **Two had passed for the wrong reason on the old code.** The hurt wolf between regions was the stronger one and attacked; its foe ran away. It now meets a foe as strong as itself and the scene also asks that it chose to leave. The asker had been told of the place before it fled, and only had the word replaced by its own sight; under a load it is still on its way when the foe comes.
- **One known red passes**: small_plant_eater-43 holds its flight from tick 10 to the end of the window with the wolf close behind it. No change here aims at that, so it may turn red again with other timing. It is taken off the list; its ticket stays open for the other case.
- **Seen, not changed**: with a foe beside it that walks as fast, a fleeing body now has a head start of one tile instead of two. Running (4c) is the answer.

- **Three finds of the recheck (2026-12-29).** (1) A walk to keep away that ended between two turns left the body idle until its next one, because every walk used to end on a turn: it now decides again at once, as a flight already did. (2) A step still asked for 10 on the readiness bar; the owner gave movement its own clock and the bar to blows and skills only (#1093 8171370268), so a step no longer asks. The mode and weather factors only divided that 10 and are gone with it. (3) A slower body that fled a faster one gave a free blow at nearly every step. The owner removed the free blow for everybody (#1093 8178325408; divergence 2.343); that change is under this one.

## Test Summary
q1193 (5cb38cf4c, main and the keeping-away change in): every changed test file, 562 passed, 1 xfailed, mypy 0.

The keeping-away change (TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE) is on this branch and lands with it: alone it made prey uncatchable while everybody walked equally fast (400 ticks without a strike). Start for all: a starving hunter beside a small plant eater. Before both: the wolf strikes at tick 16 and never kills, the spider 20 and 230. With both: wolf 66 and 160, spider 262 and 283. So `test_surv07_hunt_project_grid.py` runs its two kernel rows for 300 ticks instead of 40; what they ask is unchanged.

By acceptance criterion:
| Criterion | Test |
|---|---|
| a wolf, a troll and two people, one carrying 40, walk one road | `mechanic_scenarios/test_kind_ground_and_load_set_the_ticks_of_a_walk.py` (plain and road rows, empty-bag control) |
| travel, hunger and finished work before and after | q1194 and q1195, one day in two worlds, one seed; the table stands in the PR body |
| a kind with no row fails at load | `unit/content/test_walking_settings.py`, the schema tests of run 1 |
| real kernel, default flags, two kinds or more, a result and a control | the same scene, and its contested-tile row |
| values and conditions in data | `unit/content/test_walking_settings.py`, `unit/content/test_item_sort_weights.py` |
| content covers every kind of the daily worlds | all 14 species rows carry `walk_ticks`; `unit/engine/test_walking_clock.py` reads five |
| PR body lines | none; the planner writes the PR body |

## Files Changed
- data: `content/living/species.yaml`, `content/movement/walking_settings.yaml`, `content/world/item_sort_weights.yaml`
- src/content: `schema.py`, `settings_schema.py`, `repository.py`, `validator.py`, `matrix_settings.py`, `walking_settings.py`
- src: `core/items.py`, `core/registries.py`, `engine/walking_clock.py`, `engine/body_states.py`, `engine/movement.py`, `engine/rpg_depth.py`, `engine/interaction.py`, `progression/class_tiers.py`, `progression/leveling.py`, `domains/campaigns/survivor_rebuild.py`
- `docs/mechanics/content_usage_matrix.md`, `registries/mechanisms.yaml`
- tests: new `unit/engine/test_walking_clock.py`, `unit/content/test_walking_settings.py`, `unit/content/test_item_sort_weights.py`; updated unit core, content, engine, progression, strategic, tools and integration content tests

Run 2 adds: `core/navigation_component.py`, `engine/perception_signals.py`, `engine/tactical_approach.py`, `engine/need_pull.py`, `ai/goals/scorers.py`, `engine/work_shift.py`, `engine/tactical_rest.py`; the two tuning literal files; new `unit/core/test_is_walking.py`, `unit/engine/test_estimates_at_own_pace.py`; updated `unit/engine/test_earn_shift.py`.

Run 3 adds: `core/updates.py`, `engine/pipeline_phases/occupancy.py`, `engine/pipeline_phases/movement.py`, `engine/access_audit/declarations.py`, `engine/walking_clock.py`, `engine/movement.py`, `content/settings_schema.py`, `content/walking_settings.py`, `content/movement/walking_settings.yaml`; new `unit/movement/test_refused_step_costs_nothing.py`, `unit/movement/test_contested_tile_goes_to_the_first_started.py`; updated `unit/content/test_walking_settings.py`.

Run 4 adds: new `mechanic_scenarios/test_kind_ground_and_load_set_the_ticks_of_a_walk.py`; `docs/mechanics/` chapters 01 to 04 and `attribute_progression_contract.md`; `docs/guidelines/intentional_divergences.md`; `registries/mechanisms.yaml`.

## Completion Summary
Kind, ground, load and wounds give one number, the ticks for one tile, in one function with its values in data. A step no longer uses the readiness bar, a contested tile goes to the first started, and a refused step costs nothing.
