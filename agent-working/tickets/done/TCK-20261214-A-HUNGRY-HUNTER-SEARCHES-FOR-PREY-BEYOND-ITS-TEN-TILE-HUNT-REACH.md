---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
phase: done
date: 2026-12-14
tags: [strategy, cognition]
---

# TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH

## Title
A hungry hunter searches for prey beyond its 10-tile hunt reach instead of giving up the hunt when no prey is within HUNT_RADIUS

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 60-200; layers 2

## Request Summary
Owner #1093 7692078798 (2026-12-14, with the #1127 merge yes): file a ticket so that hungry hunters search for prey beyond the 10-tile reach. The owner wants strategy over a fixed reach, because hunting is core combat and levelling. Work it after M1, together with the cognition work.

#1127 (TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE) found why combat vanishes. A hunt starts only when prey is perceived within HUNT_RADIUS = 10.0 (src/ai/goals/opening_steps.py:108, read in _hunt_step at :137-140). When nothing is in that reach, the hungry meat-eater does not hunt at all. The Mechanics Bible ch02 now carries a limits line on this reach.

## Scope
1. Investigation: for a hungry hunter with no prey within 10 tiles, what the brain does today (which goal wins, and how long until prey comes within reach or the subject starves). Use the counts from the #1127 captures if they answer this; any new run is a queue ask.
2. Design (through rpg-designer): a search behaviour chosen by the brain, not a reflex. For example, move toward remembered or likely prey ground (knowledge and leads, vague until evidence narrows them, per the Uncertainty Rule), or widen the search over time as hunger rises (SURV-07). The search must be a goal or strategy the brain picks and can drop, per owner #1045 7548260204 (every action comes from the brain).
3. Implement the ruled design in the strategy/goal layer. Durable search state (for example, an area already searched) needs a typed model.
4. Bible ch02/ch04 and parity updates, a divergence entry, and a paired run plus a SimQ anchor re-measure, since a behaviour change moves the pillars.

## Out of Scope

- Prey that is easier to catch, hunting in a pack and leaving for new land (TCK-20261226-A-WOLF-HUNTS-LARGER-PREY-WITH-ITS-PACK-OR-LEAVES-FOR-NEW-LAND).
- Weighing harmful land on a search or a walk: the next batch (TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE).
- Balance.

## Acceptance Criteria
- A hungry meat-eater with prey only beyond 10 tiles chooses a search and either finds prey or drops the search for a better option. A deterministic test covers both outcomes.
- The search is chosen by the brain, not a fixed rule (the test covers a case where a stronger need wins over it).
- Kinds are treated equally: no split into person and non-person (owner #715 7074277591).
- The paired run and SimQ anchor sample are reported. A works/doesn't-work signal and a revert path are named.

## Related Tickets
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE (#1127, the source finding)
- TCK-20261029-HUNGER-SIDE-WAYS-HAVE-NO-DISTANCE-BOUND (the reach rules for other ways of eating)
- TCK-20261020-PARKED-HUNGER-SAFE-ROUTE-STEP-AFTER-V1
- overlap scan: 1 hit, none duplicate (TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION-OF-ITS-KILL-THEN-WALKS-OFF-TO-AN-UNRELATED-PROJECT covers what happens after a kill; this ticket covers finding prey before one)

## Related Docs
- docs/mechanics/02_combat_laws.md (the limits line from #1127)
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/life-body/survival-needs.md (SURV-06, SURV-07)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE/

## Related Code Areas
- src/ai/goals/opening_steps.py (HUNT_RADIUS, _hunt_step)
- src/ai/goals/scorers.py
- src/strategy/, src/cognition/

## Assumptions / Open Questions
- Sequenced after M1, with the cognition milestone. The design is the owner's and rpg-designer's call.
- Whether the search reads the subject's knowledge (where prey was seen) or explores outward is a design question.

## Durable state, lifecycle and clocks

No new record and no new hash version. One more row in the existing memory of known places: `sighting:prey`, one per body, the newest overwrites. It ends after `prey_sighting_ticks` (a day, data), or when a body hungry enough to hunt has come within `search_mark_tiles` and perceives nothing it would hunt. It is saved and loaded with the other known places and is not passed on as news.

## Problem

A hungry hunter only hunted prey within ten tiles, and only when it was among the five bodies that stood out most. It stood still beside prey it could see, walked past game it had seen a moment before, and a search never looked for living prey.

## Approach

The senses are the reach: prey is picked from everything the hunter perceives inside its home range, in one function that the hunt, the wake and the memory share. The newest place where it saw game is one known place, and a search by a body hungry enough to hunt goes there first. Living game is one of the foods a meat eater searches for.

## Revert Path

Revert the PR. An old save with a sighting still loads: it is an ordinary known place that ages out.

## Implementation Notes

Commits: `0be8cb1413e6b02966c4b4ed2e49dbb9819b6bd1` (points a to d), `080ba3aeaa0f1120896c15f2332b24c4d98ddbd3` (point e).

Decided:
- One test for "prey I would hunt" (`src/engine/huntable_prey.py`), read by the hunt step, the early waking and the sighting writer. Its outer bound is `PerceptionGate.sight_bound`.
- The sighting is one known place, `sighting:prey`, data `prey_sighting_ticks` 2400. No new saved field; a body holding none keeps its digest.
- "Stands at it and perceives no such prey" is read only while the body's hunger allows a hunt: a fed body perceives nothing as prey, so its standing there says nothing; the age rule still ends the place.
- "Stands at it" is the same tile. A sighting is searched when its cell's mark is newer than its tick.
- A still prey refreshes the record only every `known_place_refresh_ticks`, as any known place.

Tried and failed: a first control scene had no region, so no search opened; splitting the prey test into fed and hungry forms was undone, as a fed body has no prey relation.

Left to do: plan section 3 point f, sections 4 and 5; docs (rpg-planner).

Moved pins: none seen in the runs under Test Summary. Time per tick (`frontier_living_world` seed 42, 600 ticks) and how often a sighting is rewritten were not measured: the worker has no measurement form on this host.

Changed old tests, each with its rule:
- `test_place_id_prefix_contract.py`, `test_hiring_and_shop_places_are_known_places.py`: a fourth place class (ch04, known places); the checkpoint rows reach it.
- `test_perception_calibration.py`, `test_content_hotpath_guard.py`: the new required data value.
- `tests/architecture/faction_verdict_sites.yaml`: the one pinned site moved from `_hunt_step` to `huntable_prey` (same reason row).
- `tests/architecture/tuning_literal_allowlist.yaml`: `HUNT_RADIUS` row removed, the literal is gone. The frozen baseline is not touched.
- `test_mechanism_registry_completeness_check.py`: unbound files 307 to 308 for `huntable_prey.py` (rpg-planner binds).

Open: A sighting that cannot be reached relies on the give-up mark on its cell or on age; no test covers it.

### Run 2: review corrections and point f

Commits: `8ec65280e1577e6ff01c8e1fd153074449a6980e` (corrections), `f88b8f1011ac51c2991f57ce76450f84b8fd18b6` (point f).

Decided:
- One range test (`way_in_range`) and one meal test (`first_meal`); a slot with no quantity counts as one.
- `tools/rpg_measure/subject_trace_summary.py` reads the hunt reach from the perception gate; its own `HUNT_RADIUS` is gone.
- Not folded into `first_meal`: `ways.py` (no quantity test, so a zero-quantity stack answers differently), `food_observation.carried_food` (lists every edible stack, is not a first-of), `tactical_rest.py` (out of this run's limits).
- The two neighbour sites that ask for faction hostility only say so in a comment (CONFLICT-05).
- Living game is a class of the food search for a body with a carcass diet, in the hunger project only (not the errand walk). At night, from `search_night_hunger_line`, one perceivable food is enough and the mark is the short one.

Tried and failed: moving the night branch into new helper functions counted as a new name switch in the architecture test, so `is_night` stays in `search_probe`; the first version was over the cognitive-complexity line, hence `_night_probe`.

Left to do: plan sections 4 and 5; docs (ch04 "Known places": the prey class and the night any-one rule), parity rows and mechanism binding (rpg-planner).

Moved pins: none seen. Time per tick and sighting rewrite frequency were not measured (no measurement form).

Changed old tests, each with its rule:
- `test_wolf_starve_kit.py`: the summary's hunt reach is the gate's sight bound.
- `test_search_cells.py` (dragonkin, no searchable food): living game is searchable food for a meat eater, so the test stubs it off.
- `test_a_search_in_the_dark_ends_and_the_body_sleeps.py`: it may eat in the dark once its hunger reached `search_night_hunger_line` (plan section 3 f, "any one class is enough at night from that line on"). Human and orc cross 95 at night and eat at the inn at tick 2599.

Finding (not changed): a wild creature gets no hostility bonus in neighbour saliency (faction only), so nearer bodies can push a predator out of the top five.

Test results on the final code: `tests/unit/engine`, `strategic`: 5440 passed, 3 skipped. `tests/unit/ai`, `content`, `observability`, `tests/architecture`: 3226 passed, 1 skipped. 17 hunt, hungry, search and carcass scenarios: 74 passed, 1 xpassed. mypy: no new errors. Import contracts: 18 kept. Code health: 0 new, 0 worse.

### Run 3: one still-body description, plan section 4

Commits: `9e98b75c3bd5cd68346c1a0329f48d2908efade6` (one description), `bc0b9fe9b4e4df31fa3c6f1b6b1423b6b30cf391` (section 4, ticket TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY, notes there).

Decided: `body_presence_signals` in `perception_signals.py` gives what a still living body gives off; `emitted_signals`, `still_body_ceiling` and the prey-search signals use it. No behaviour change.

Tried and failed: nothing on the correction.

Left to do: plan section 5; the wide test check; docs (ch02 and ch04 hunt switch, divergences, parity) are rpg-planner's.

Moved pins: none seen. Changed old tests: none for the correction.

### Run 5: review findings F1 to F3 (plan section 6)

Decided:
- F1: the sighting is read and dropped by one test, `hungry_enough_to_hunt` (`src/engine/huntable_prey.py`), used by the search step, the writer's forgetting and `huntable_prey`.
- F2: a sighting is dropped from within `search_mark_tiles` of it (`manhattan_tile_distance`), on a perception tick.
- F3: `_night_probe` with nothing to look for in the dark answers `PROBE_TOO_DARK`; the caller has already found something to search for by day.

Tried and failed: a second herd layout for the wolf scene (three eaters spread around the wolf) passed without the change, so only the line herd is kept.

Left to do: docs are rpg-planner's. Time per tick is still not measured (no measurement form).

Moved pins: none seen. Changed old tests, each with plan section 6:
- `test_prey_sighting_places.py`: "stands at it" is now "has come within `search_mark_tiles`".
- `test_a_search_in_the_dark_ends_and_the_body_sleeps.py`: the night-meal assertion reads the hunger just before the meal, not any time in the run (it passes before and after the change).

Test results: `tests/unit/ai`, `strategic`, `engine`, `content` and 16 hunt, hungry, search and carcass scenarios: 6790 passed, 3 skipped, 1 xpassed. mypy: no new errors. Import contracts: 18 kept. Code health: 0 new, 0 worse.

## Test Summary

- After the first CI run: two tests changed with their rule. `test_decided_flight_holds...[small_plant_eater-45]`: on main the wolf lost this prey after 40 ticks; now it holds the chase to the edge of the world (x = 10), where the cornered prey turns on it (ch04, "a run into a dead end is none"). The test excuses only an end with the world's edge straight behind the prey. `test_forbidden_meal...`: the eating step asks `first_meal` now, so the test opens the diet gate there.
- Events `hunt_started` and `hunt_ended` (added after the second reading): `tests/unit/observability` with the hunt scenes, 1691 passed, 1 skipped. In 2,000 ticks of frontier_marches 8 hunts started, two of them at 11 tiles and one at 16; 2 ended with the prey dead, 6 given up.
- After the review findings (aa5e4d23d, main with wounds in): `tests/unit/ai`, `strategic`, `engine`, `content` and 16 hunt, hungry, search and carcass scenarios: 6790 passed, 3 skipped, 1 xpassed. Run 4: `tests/tools` 10001 passed, `tests/architecture` 406 passed.
- Three worlds, 4,000 ticks, one run each on main b3e116149 and on aa5e4d23d. Hunts that ended in a kill: frontier_marches 7 and 6, wilderness_survival 1 and 2, crowded_frontier none and none. Alive at the end: 34 and 33 of 68, 9 and 8 of 17, 26 and 26 of 38. Mean hunger of the spiders 30.8 and 22.0, of the wolves 31.0 and 30.1 in frontier_marches, 37.5 and 40.5 in wilderness_survival. So the worlds as a whole hardly change: they hold little game.
- Processor time per tick: 152 and 160 ms, 26.2 and 26.5 ms, 74 and 78 ms, on a shared machine. A hunter rewrites its sighting 12 to 28 times in 1,000 ticks.

- `tests/unit/engine`: 4035 passed, 3 skipped.
- `tests/unit/ai`, `strategic`, `content`, `tools`, `observability`, `tests/architecture`: 6682 passed, 2 skipped.
- `tests/unit/world`, the new sighting unit tests and 16 hunt, hunger, search, carcass and starvation scenarios: 1002 passed, 1 xpassed.
- mypy: no new errors. Import contracts: 18 kept, 0 broken. Code health: 0 new, 0 worse.

## Files Changed

- src/engine/huntable_prey.py (new), known_places.py, perceived_neighbours.py, perception_signals.py, appraisal.py
- src/ai/goals/opening_steps.py, live_record_route.py, present_threat.py; src/systems/strategic_systems/entity_target_objective.py
- docs: ch04 "Hunting", ch02 "The reach of a hunt", divergence 2.383, STRAT-394, STRAT-395

## Completion Summary

A hungry hunter goes after any prey its senses show inside its home range, is woken by prey coming into reach, returns to where it last saw game, and searches for living prey. Acceptance: both outcomes of a search and the stronger need are tested in real kernel scenes with a control; no kind is named. The paired run of three worlds is in the PR; the SimQ anchor sample is replaced by the daily batch (#1093 8024911069).
