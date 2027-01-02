---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT
phase: done
date: 2026-12-27
tags: [strategy]
---

# TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT

## Title
A creature knows what land costs it

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 8; src 80-250; layers 2

## Request Summary
Asked by rpg-planner, 2026-12-27. No work before rpg-planner sends it.

A region with a hazard takes health from most bodies on it, and nothing in the choice of goals knows this. Bodies stand there with no goal, or walk there for a goal, and die.

## Scope
1. Write the design first. One goal, weighed against the other goals by what the land costs this body: no reflex, no threshold branch, no kind or role in the test.
2. The design also covers a goal whose target lies on land that hurts the body.

## Out of Scope
- Where a body rests: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES (divergence 2.320).
- How much damage a body takes: TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE.
- New hazards or other hazard levels.

## Acceptance Criteria
- Real kernel, two kinds on the same harmful land: the one it harms leaves by its own choice, the one that endures it stays; control: the same land with no hazard.
- A strong enough other goal still keeps a body there.
- A goal's target on harmful land is weighed with that cost.
- The PR body has its SimQ coverage line.

## Related Tickets
- TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE
- TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
- TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER

overlap scan: the todos about hazards were read. The first covers the damage, the third the steps of a fight; none covers leaving.

## Related Docs
- docs/plans/systemic_world/v1_disclosure.md (H1: subjects do not leave or avoid a draining regional hazard)
- docs/world_rules/space-environment/environment.md (ENV-08)
- docs/mechanics/05_world_evolution.md (Hazard Impacts)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES

## Related Code Areas
src/ai/goals/scorers.py, src/world/environment.py, src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Does a body know a hazard only by feeling it, or also from memory or from others? For the design.

## Durable state, lifecycle and clocks
One `leave_land` project per body, held like any other; it ends on a harmless tile. No new saved field, no clock.

## Problem
Seen on `frontier_living_world`, main 64421f78f, governor pinned:
- Seed 42, goblin 23: no goal from t78 to t158 on the haunted battlefield (level 4), health 31 to 21; it then rested there and died at t346.
- Goblins 23 (seed 42), 28 (seed 43) and 30 (seed 43) were led onto that land by the `own_land` goal: its target tile lies there.
On the branch of the recover ticket (8fec89741), seeds 42 to 47, 3000 ticks: 42 hazard deaths, 14 of them with a goal other than recover or with none (hunger 8, retreat 4, none 2).

## Approach
One number, `land_cost`: the share of the health left that the way and the stay would take. Every goal pays it in one place, and one new goal in the last place leads off such land. The numbers are rows in `hazard_settings.yaml`.

## Revert Path
Revert the PR.

## Implementation Notes
The paths of the bodies are kept on the ubuntu host with rpg-planner-ubuntu.

### Step 2, first half: every goal pays for the land it needs (2027-01-01)
Decided:
- `engine/land_cost.py` (`land_cost`, the rows), `ai/goals/land_price.py` (`price_land`), one call in `_rank_tier5_candidates`. Rows per goal kind in `hazard_settings.yaml`.
- "Sees" = within 10 tiles on each axis (`DEFAULT_RADIUS`), the same by day and night.
- Ticks left of a running act: the current project's kind is the goal's and the goal's target id is the action record's target number.
- The part of a score a pressing need added (`escalation`) is cut only once the rest is gone.
- A new node is timed by its own `required_ticks`; a held one by the content row of the kind the body remembers, so no new true-map lookup is needed.
- A route that names a node is priced where the body remembers it (`GoalScore.land_pos`; nothing walks to it).
- The trace has `land_price`, keeps a goal priced to 0 listed, and keeps schema version 1.

Tried and failed: reading the node from the true map (the allowlist guard refused it, rightly).

Left: `leave_land` and its rows; docs (ch04, ch05, trace contract) and closing.

Open:
- `better_gear` by buying ends on arrival but pays the row's 300 ticks (the plan's table says way and stay).
- A hunt step pays the hunger row's 10 ticks; an ask pays no stay; a look pays its whole ticks while it runs.
- Finding, not fixed: `test_near_wild_is_survivable_deep_wild_is_not.py::test_control_arm_the_worker_that_stays_in_the_deep_forest_dies_of_it_within_the_computed_time`
  fails (the worker is alive at tick 1000 with 37 health). By arithmetic it is the tolerance of TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE: the test
  computes 640 ticks at a share of 1; at 0.5 the human needs about 1370, over the window of 1000. Not confirmed by a run without the price.

Moved world pins: none seen; world runs and measurements were not run.

Changed old tests: `test_mechanism_registry_completeness_check.py`, unbound files 298 -> 300 (the two new src files; rpg-planner binds).

### Step 2, second half: the goal `leave_land` (2027-01-02)
Decided:
- `better_gear` by buying ends on arrival: the way's row (`errand_ways.Way.stay_ticks`) is 0, and the gear scorer copies it.
- `rest_tile.harmless_tile_near` (the rest search, both door clearances, then the nearest known harmless place) and `land_harms`.
- `ai/goals/leave_land_scorer.py` bids 20 with `GoalScore.last_resort`; `_rank_tier5_candidates` keeps such a score out of boosts, price and modifiers and puts it last; `needs_a_new_place` never refuses it. The goal is met when the land under the body takes nothing.
- Its target id `leave_spot` is in `_MOVING_TARGET_IDS`, `_walked_to` and the exact-tile rule of `tactical_objective`.
- The switch rows needed no code: the existing margin gives them.

Tried and failed: importing `engine.rest_tile` into the strategic pass (import contract phase18 refused it); the read goes through the scorer module.

Left: the event `left_harmful_land`, the real-kernel scenes, docs (ch04, ch05, trace contract), closing.

Settled by rpg-planner-ubuntu (2027-01-02):
- The trim: one live `leave_land` project stands outside the capacity trims, like the one hunger and one sleep project of SURV-07. The body keeps its walk off and drops no waiting project and no accepted contract for it. The plan line that the trims need no change was wrong.
- The lock: ch04 says that it holds only a hurt or threatened body. The margin row stays on the default profile; no guard for a profile that nothing makes.

Open (for rpg-planner), as found:
- **The capacity trim removes the new `leave_land` project when no place is free.** `CapacityEnforcementPhase` trims by lowest stored score and does not spare the current project; `leave_land` scores 20.
  Run with one place and one waiting project of score 50: the pass makes `leave_land` current, and the same update's trim puts its id in `projects_remove`. The plan says the current project is never removed and the trim is not changed, so nothing was changed. `DetourSuggestionSystem`'s trim does spare the current one.
- A lock does not hold a body above 80% health with no hostile by (STRAT-236), so "a fresh goal's lock holds up to 10 ticks" is true only of a hurt or threatened body.
- The margin row reads the default `CognitionProfile` (9). `CapacityService.derive_profile`, which nothing calls, would give up to 27.

Moved world pins: none seen; world runs and measurements were not run.

Changed old tests: `test_land_cost.py`, `leave_land` added to the unpriced kinds (plan step 2, goal table); `test_mechanism_registry_completeness_check.py`, unbound files 303 -> 304 (the new scorer file; rpg-planner binds).

### Step 2, the scenes (2027-01-02)
Decided:
- `tests/mechanic_scenarios/test_a_body_leaves_land_that_harms_it.py`: three scenes, level 2 natural land. The food the body walks to is a berry thicket, staged as a known place.

Tried and failed (staging faults, not the price):
- Meat as the food: the hunger goal takes a carcass only within reach, so it was never walked to, on harmless land too.
- A thicket not staged as known: in the bare scene state the body's known places stayed empty, so it walked off the land.

Left: closing and wide runs (rpg-planner-ubuntu). Docs: no scene contradicts ch04.

Open (seen, not looked into): why the bare scene state writes no known place for a thicket 4 tiles from the body.

Moved world pins: none seen; world runs and measurements were not run. Changed old tests: none.

## Test Summary
- Units: `tests/unit/engine/test_land_cost.py`, `tests/unit/ai/test_land_price.py`, `tests/unit/ai/test_leave_land.py`, `tests/unit/observability/test_leave_land_events.py`, rows in `test_rest_tile.py`.
- Real kernel (`tests/mechanic_scenarios/test_a_body_leaves_land_that_harms_it.py`), each with its control: the harmed kind walks off and stays off while the enduring kind has no such goal; a hungry body goes to the food on harmful land and eats; a body that crosses such land for food does not turn back.
- Wide run of the three tickets together on ab01b9ee0 (fast set): mechanic scenes 1,163 passed; units 17,377 passed; integration, simulation quality and refactor 1,426 passed; architecture, arena, regression and the rest 4,310 passed; tests of the tools 9,967 passed.
- What failed there: three compile reports of the worlds that were generated again were out of date (compiled again, green now); five arena tests, the 5k run and the bravery quartile fail with the same figures on main 5612b462e without this change (rpg-planner repairs the arena tests, the other two are listed as known reds); `test_arena_5v5_startup` checks the memory of the whole test process and passes when the arena runs alone; one test of the worker sandbox expects its folder under /tmp, and this run's was elsewhere.
- After the last edits: units of the engine, combat, world generation and tools, the land scenes and the world freshness tests: 6,666 passed, 4 skipped. After the cover search was rewritten: 645 passed.

## Files Changed
- config/simulation_quality/scoring_weights.yaml
- data/content/strategy/activity_settings.yaml
- data/content/world/hazard_settings.yaml
- data/worlds/dungeon_crawl/resolved/assembly_report.json
- data/worlds/dungeon_crawl/resolved/provenance_manifest.json
- data/worlds/frontier_extended/resolved/assembly_report.json
- data/worlds/frontier_extended/resolved/provenance_manifest.json
- data/worlds/generated_frontier_3_42/resolved/assembly_report.json
- data/worlds/generated_frontier_3_42/resolved/provenance_manifest.json
- data/worlds/simq_scale_stress_seed42/resolved/assembly_report.json
- data/worlds/simq_scale_stress_seed42/resolved/provenance_manifest.json
- docs/event_ledger/entity.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/05_world_evolution.md
- docs/observability/goal_choice_trace_contract.md
- docs/parity_ledger/strategic_cognition.yaml
- docs/parity_ledger/world_dynamics.yaml
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md
- docs/plans/systemic_world/v1_disclosure.md
- docs/simulation_quality/event_type_coverage.md
- docs/world_rules/life-body/body-condition.md
- docs/world_rules/scenarios/life-body-batch-05.md
- docs/world_rules/scenarios/space-environment-batch-04.md
- docs/world_rules/space-environment/environment.md
- src/ai/goals/__init__.py
- src/ai/goals/adventure_scorer.py
- src/ai/goals/base.py
- src/ai/goals/curiosity_scorer.py
- src/ai/goals/gear_scorer.py
- src/ai/goals/land_price.py
- src/ai/goals/leave_land_scorer.py
- src/ai/goals/live_record_route.py
- src/ai/goals/opening_steps.py
- src/ai/goals/scorers.py
- src/content/actions.py
- src/content/schema.py
- src/core/strategic.py
- src/engine/errand_ways.py
- src/engine/land_cost.py
- src/engine/rest_tile.py
- src/engine/tactical_objective.py
- src/observability/cognition/goal_choice_trace.py
- src/observability/extraction/strategy.py
- src/observability/shapers/strategy.py
- src/systems/strategic_systems/intelligence.py
- src/worldgeneration/generator.py
- tests/mechanic_scenarios/test_a_body_leaves_land_that_harms_it.py
- tests/unit/ai/test_land_price.py
- tests/unit/ai/test_leave_land.py
- tests/unit/engine/test_land_cost.py
- tests/unit/engine/test_rest_tile.py
- tests/unit/observability/test_leave_land_events.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tools/rpg_measure/goal_classes.json

## Completion Summary
Every goal that leads onto land that harms this body now pays for it: its score falls with the share of the health left that the way and the stay would take. A body whose land harms it also has one more goal, to leave. That goal stands in the last place, so it wins only when nothing else is worth the harm, and it ends on a harmless tile with one event, `left_harmful_land`. A strong enough need still keeps a body there or leads it there.

Named limits (ch04): unseen land on the way is not priced, a route does not go round harmful land, places of one goal are not compared by their land, and with no harmless place known a body stays as before.
