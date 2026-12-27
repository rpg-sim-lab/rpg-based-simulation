---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED
phase: done
date: 2026-10-19
tags: []
---

# TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED

## Title
A meat-only body gets a `harvesting` goal at a non-food node: harvesting is open to every body; it must be open only to a kind that declares the capability (D56).

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by the v1 gate's V4 hits (frontier_living_world seeds 44 and 45, run 39212800104 on 864f7b281). A wolf (seed 44, entity 49, kind alpha) and a spider (seed 45, entity 32, kind predator_hunter), both bodies whose diet is exactly meat, gather a non-food herb node. V4 itself was a false positive of an item-blind key (fixed by TCK-20261019-V4-COUNTS-CONSUMPTION-NOT-ACQUISITION, which counts consumption); this ticket is the underlying rule gap.

Origin: `HarvestScorer.score` (src/ai/goals/scorers.py:19-49) scores the nearest resource node at 50/distance, and its only diet gate is `_may_gather` (scorers.py:52-54): "a food item the subject's diet cannot eat is not gathered; **anything that is not food is gathered as before**". Herb is not food (`food_class("herb")` is None), so a meat-only body passes, the goal wins when nothing scores 20 or more above it (intelligence.py ~1584-1613), a `harvesting` project is made, and `interaction.py:157-166` completes the node transfer for any body. Wolf 49's project started at tick 732 (no project at tick 712, hunger 22, so not a hunger goal).

## Scope
- Replace `_may_gather`'s "anything that is not food" with a declared gather capability on the kind, read from content (D56: no species names in code), so harvesting is open only to a body whose kind declares it.
- One variable: who may take a material from a node.

## Out of Scope
- The V4 metric (done in TCK-20261019-V4-COUNTS-CONSUMPTION-NOT-ACQUISITION).
- The other dead name-checked rules (D78 list in v1_disclosure.md).

## Acceptance Criteria
Split by rpg-planner's ruling: "1) Food by diet, materials by the trait; I accept that AC1 is worded wider". The trait is the existing `tool_user` ("No new trait"; "Troll and dragonkin: no"; "Unknown species ungated, as diet").
- A catalog kind without `tool_user` never gets a `harvesting` goal at, or takes from, a node that yields a non-food item (wood, ore, herb); a kind with it still does. No species name appears in the scorer.
- A food item on a node is gathered by diet, with or without `tool_user`.
- A body of an unknown species is not gated, as for diet.
- Scene: a wolf and a human beside the same wood node, both after a visit; the human gathers, the wolf does not and goes on with something else instead of standing there. Control: the wolf's species with the trait.

## Before-numbers (from the traces, no extra run; not re-measured: no full-world runs before a merge, #1093 8024911069)
- Seed 44 (frontier_living_world, 5000t): wolf 49 completed 8 accepted node transfers of herb at ticks 745, 774, 851, 895, 950, 994, 1049, 1093, alternating a `harvesting` project (objective harvesting_10009) and `resolve_blocker` (blocker_node_10009), node 10009; harvesting begins at tick 732. These were the only meat-only node transfers in the run.
- Seed 45: spider 32 completed 4, at ticks 977, 1011, 1058, 1066, node 10001 (herb).
- Not measured: the number of ticks spent walking to and channelling the node (the probe logged completions only).

## Related Tickets
- TCK-20261019-V4-COUNTS-CONSUMPTION-NOT-ACQUISITION, TCK-20261014-EVERY-COMPILED-LIVING-BODY-RESOLVES-TO-A-DECLARED-DIET-OR-THE-WORLD-DOES-NOT-COMPILE (D74)

## Related Docs
- docs/plans/systemic_world/v1_disclosure.md; /mnt/data/scratch-rpg-implementer/v1_gate_fails_A.md (trace)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED/

## Related Code Areas
src/ai/goals/scorers.py (HarvestScorer, _may_gather), src/systems/strategic_systems/intelligence.py (goal selection, blocker_node), src/engine/interaction.py, src/systems/strategic_systems/detour.py, src/engine/domain/lead_routing.py (`can_act_on_material`).

## Assumptions / Open Questions
- Ruled: the species' `tool_user` trait. The visit scene needs PR #1424, not yet in origin/main (2026-12-26).

## Durable state, lifecycle and clocks
No new durable field and no content change. The existing species trait `tool_user` is read through the catalog (immutable per species).

## Problem
Taking a non-food item from a resource node is open to every body; a wolf or spider cuts wood or picks herbs.

## Approach
Materials need the existing `tool_user` species trait, food follows diet; one predicate, read at selection and at authoritative apply. See the plan.

## Revert Path
Revert the PR: a predicate and its call sites; no saved state depends on it.

## Implementation Notes
- Planned 2026-12-26 on rpg-planner's brief (back from the cognition-rework backlog note below).
- MOVED OUT of systemic_foundation (M1) to the cognition-rework backlog, 2026-11-25. Owner ruling #715 7157496515 Q2 (only HARD K1-K5 repairs stay); rpg-designer's classification posted as #715 7157686023 and recorded by the lead as 7157730160. Reason: a rule gap with no liveness or conservation effect; the V4 hits were a false positive.
- Divergence number: 2.305.
- Watch after merge: wood and ore taken by animals falls to none; wolves' time with no goal. Wrong if a tool user stops gathering.
- Implemented 2026-12-26: `appraisal.can_gather_item`; read in `HarvestScorer.score` (as `accept=`), `ResourceOpportunityProvider`, `lead_search.selected_lead` and `_material_wanted`, `interact_target_unavailable` (now takes the entity, returns `CANNOT_GATHER`), `tactical_objective` arrival (`_way_closed`, `_cannot_gather`), `InteractionSystem._offered_items` (counted as `INTERACTION_CANNOT_GATHER`). Deviations are in the plan.
- The wolf and human scene runs on main alone (rpg-planner): both stand beside the node from the start, no visit.

## Test Summary
Result: host job q892 (at fd9d4ad0d) had one red, in the new scene's control; host job q906 (at 9336a0401) was green. Changes made after 9336a0401 have not been run (syntax checked by `ast.parse`). After the merge of main (5f60d6ae54, gathering as one held work): code health OK (rc 0).
Approved test edit: the last assert of `tests/unit/ai/test_hunt_steps.py::test_a_meat_only_body_does_not_harvest_a_berry_thicket_through_the_generic_harvest_goal`.
- Old: `assert HarvestScorer().score(_knowing(wolf, st_ww), st_ww).utility > 0.0` (a wolf beside a wood node).
- New: that score is `== 0.0`, and beside it a person on the same node scores `> 0.0`.
- Why: planner ruling, materials are gated by `tool_user`.

Test reds found after close, fixed on rpg-planner's rulings (not re-run):
- `tests/unit/content/test_kind_properties.py::test_no_behaviour_module_reads_a_label_list`: the test is unchanged. `appraisal.py` no longer reads `natural_traits`; `body_verdicts.kind_facts` reads `tool_user` into `BodyFacts.tool_user` and `can_gather_item` asks it.
- `tests/unit/engine/test_tactical_objective_arrival_rule.py`: the `has_arrived` call count goes from 4 to 5, with the fifth site (`_closed_node_end`) named in a comment. Why: the new site uses the shared arrival rule.
- `tests/unit/engine/test_leads_without_coordinates.py` (11 reds) and `tests/mechanic_scenarios/test_region_lead_is_walked_and_searched_through_kernel.py` (2 reds): neither test changed. The body without `kind` was not a test stand-in (the ruling's assumption) but the production view in `lead_search.with_area_searches`, which now carries `kind=entity.kind`.

Limits: a material blocker held by a non-gatherer gives no destination, so it is no errand (since main's #1430 removed the town-centre fallback).

Merge of origin/main (1f93a1874): one text conflict, the divergence list; both entries kept, 2.304 (main) before 2.305 (this ticket).
Scenes of main's #1431 in `tests/integration/strategic/`, changed on rpg-planner's ruling (not run). The harvester is a non-human tool user in the 6 cases; every claim, count and control is unchanged.
- Old: a `wolf` gathers a `stone_outcrop` in `test_a_successful_harvest_files_no_blocker[wolf]`, `test_a_harvester_on_its_second_walk_answers_a_foe_that_has_struck_as_another_walker_does[wolf]` (`FOE_OF["wolf"] = "human"`) and the four cases of `test_a_wolf_on_its_way_to_a_node_takes_up_a_hunt_it_sees`.
- New: the body is a `goblin` in all three (`FOE_OF["goblin"] = "human"`); the last test and its module docstring are renamed to say goblin.
- Why: the wolf at a stone node is what this ticket forbids, so the scenes were wrong, not the code. `test_a_resolve_blocker_project_ends_when_its_blocker_is_cleared` stays on the wolf: it has no harvest.
- Deer, from reading: `deer` is not a catalog species, so no diet preys on it. The body takes it up as a faction foe (`MONSTER_HORDE` against `HERO_GUILD`), for the goblin by the same path as for the wolf. No score, hunger or faction was changed.

## Files Changed
- src/engine/appraisal.py, src/engine/interaction.py, src/engine/lead_search.py, src/engine/tactical_objective.py, src/engine/domain/core_actions.py, src/engine/pipeline_phases/actions.py
- src/ai/goals/scorers.py, src/world/providers/resources.py, src/core/enums.py, src/core/food_taboos.py, src/engine/body_verdicts.py
- src/systems/strategic_systems/detour.py, src/engine/domain/lead_routing.py
- tests/unit/engine/test_gather_capability.py, tests/mechanic_scenarios/test_only_a_tool_user_gathers_a_material.py, tests/unit/ai/test_hunt_steps.py, tests/unit/engine/test_tactical_objective_arrival_rule.py
- tests/integration/strategic/test_a_harvester_weighs_its_goals_on_its_way.py, tests/integration/strategic/test_a_harvester_answers_a_foe_that_has_struck.py, tests/integration/strategic/test_a_harvest_files_only_a_blocker_that_can_end.py
- docs/mechanics/03_economic_laws.md, docs/guidelines/intentional_divergences.md (2.305)
- agent-working/stored_artifacts/TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED/investigation.md, plan.md, test_plan.md

- Limit: a generic node lead ("resource_node") is refused to a body without tools, even for a food. No writer in src gives a lead that subject today (planner, by reading).

## Completion Summary
A resource node's non-food item is now taken only by a species with `tool_user` (unknown species ungated); food follows diet as before. One predicate is read at selection, arrival, dispatch and authoritative apply. The detour suggestion asks it once per lead (`LeadRoutingSystem.can_act_on_material`). Host job q931 ran at 3f16b28e21: 18467 collected; touched 97 passed; units 15668 passed, 13 skipped, 1 known red (test_live_anomaly_worker, TCK-20261227-A-WORKER-TEST-FAILS-WHEN-THE-TEST-PROCESS-IS-OVER-512-MB); scenarios 834 passed, 5 xfailed; integrity 31 passed; architecture 409 passed; mypy, health and import contracts clean. Integration hit its wall at 1277 of 1504 and is not complete; its one red is the known bravery scene (test_bravery_quartile_combat_rate_2x). Second jobs at d37ae2f1b0 (main 64421f78ff merged): q941, the unrun tail (world, worldassembly, worldbuilding), 225 passed; q940, touched tests and scenarios with mypy, 891 passed, 5 xfailed, mypy clean, 1 over its resource time limit (test_defeat_deaths_are_recorded_in_unscripted_corpus_play, no assertion failed); q947 re-runs that file with the large budget.
