---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED
artifact_type: plan
tags: []
---

# Implementation Plan — TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED

## Summary
A species declares, as a natural trait in content, that it gathers materials (`gathers_materials`). Food is unchanged: a body takes a food item from a node when its diet eats it (`src/engine/appraisal.py:61-77`). Any other item is taken only by a kind with the trait. One predicate, read where a node is chosen and again at authoritative apply. No kind or role is named in src.

## Property and who loses gathering
Trait in `data/content/foundation/traits.yaml`, listed in `natural_traits` (`data/content/living/species.yaml`), read through the catalog as `keeps_coin` does (`src/engine/serves.py:23-27`).

| Species | Diet (body model) | Materials today | Proposed | Food from nodes |
|---|---|---|---|---|
| human, goblin, orc, elf, dwarf, lizardfolk | plant, meat, prepared | yes | keeps (declares) | unchanged |
| troll | plant, meat, prepared | yes | loses (Q2) | unchanged |
| dragonkin | meat | yes | loses (Q2) | none exists (no meat node) |
| wolf | meat | yes | loses | none |
| spider | meat | yes | loses | none |
| small_plant_eater | plant, graze | yes | loses | keeps graze and plant |
| undead | [] | yes | loses | none |
| slime | [] | yes | loses | none |
| spirit | [] | yes | loses | none |

Rule of thumb used for the content choice: the kind is authored with both `tool_user` and `person`. It is written per species, not derived in code, so a fantasy kind declares it for its own reasons.

Why food stays on diet: `small_plant_eater` feeds only by taking graze from nodes. One boolean over all gathering would either starve it or leave it cutting wood (the same defect as the wolf). This departs from the ticket's first AC as worded (Q1).

## Unknown species
A body whose kind is not in the species catalog keeps today's behaviour, as the diet gate does (`appraisal.py:61-77`): compiled worlds refuse a body with no species (`worldbuilding/diet_declaration.py`). The two allowlisted kinds (`src/core/species.py`, world_boss and magical_demonic_entity, both behind OFF flags) fall here (Q3).

## Paths that take from a node, and what closes each
| Path | Where | Closed by |
|---|---|---|
| Generic harvest goal | `src/ai/goals/scorers.py:65-91` | Step 2 |
| Held harvest continuation | `scorers.py:40-62` | no edit: species is fixed, so a forbidden project cannot be created |
| Forage opening step | `src/ai/goals/opening_steps.py:84-96` | food only, already diet-filtered |
| Adventure GATHER_RESOURCE route | `src/world/providers/resources.py:49-98`, `domains/adventure/mapper.py:38` | Step 2 |
| Material blocker / quest detour walking to a node | `src/engine/lead_search.py:93-105`, `ai/goals/told_area.py:16-19` | Step 2 |
| Arrival at a node objective (direct INTERACT) | `src/engine/tactical_objective.py` `_reach_location_step`, `_harvest_at_node` | Step 3 |
| Direct INTERACT action or intent | `engine/domain/action_router.py:110`, `core_actions.py:638-647`, `intent/action_intent.py:178` | Step 3 |
| Completion and transfer (authoritative) | `src/engine/interaction.py` `_offered_items` | Step 4 |
| `HarvestSystem`, `HarvestAction` | `systems/world_systems/harvesting.py`, `actions/harvest.py` | no caller in src (tests only); not touched |
| Quests and economy | rewards and purchases | no node transfer of their own; they use the rows above |

## What a body does at a node it cannot gather
Nothing is gathered. No INTERACT task, no harvest project, no material blocker. A visit (PR #1424) ends ARRIVED as it does now and the next decision runs. If an objective pointed at the node, it ends ABANDONED / `ProjectEnd.WAY_CLOSED`, the existing end for an arrived-and-closed way. It may remember the node.

## Steps

### Step 1 — Trait and predicate
**Files:** `data/content/foundation/traits.yaml`, `data/content/living/species.yaml`, `src/engine/appraisal.py`
**Change:** Add trait `gathers_materials`, appended last to the six species above. Add `can_gather_item(entity, item_id) -> bool` beside `can_eat_item`: if `food_hunger_recovery(item_id) > 0` return `can_eat_item`; else look up the species with `get_kind_properties(species_of(entity))` (`behavior_consumers.py:94-98`); species None returns True; otherwise the trait is in `natural_traits`. Read the species catalog, not `identity.traits`.
**Do NOT touch:** diets, body models, `tool_user`, `person`.
**Verify:** test_plan T1.

### Step 2 — Selection
**Files:** `scorers.py`, `world/providers/resources.py`, `engine/lead_search.py` (and `told_area.py` if the region or lead route bypasses it)
**Change:** `HarvestScorer.score`: pass the predicate as `accept=` to `known_place_of` (`known_places.py:614`, a refused place is skipped), and delete `_may_gather`. Today the nearest node is picked first and then rejected. Provider: skip a node whose `yields_item` fails the predicate. Material search: for a material the body cannot gather, give no destination and start no area search (`lead_search.py:93-105`, `:159`, `:174`).
**Do NOT touch:** utility numbers, `_forage_step`, known-place writing.
**Verify:** T2, T3.

### Step 3 — Arrival and action
**Files:** `engine/tactical_objective.py`, `engine/domain/core_actions.py`, `core/enums.py`, `engine/pipeline_phases/actions.py`
**Change:** `_reach_location_step` and `_harvest_at_node`: when the body cannot gather the node's item, issue no INTERACT and end the project WAY_CLOSED. This is required: a written INTERACT task on a node with charges is held without a brain (`scheduler.py:98-103`). Add `ReasonCode.CANNOT_GATHER`; `interact_target_unavailable` takes the entity and returns it; add it to `_ENDS_HELD_INTERACT_REASONS` (`actions.py:43-46`).
**Do NOT touch:** ground item, corpse and chest interactions.
**Verify:** T4.

### Step 4 — Authoritative apply
**Files:** `engine/interaction.py`
**Change:** `_offered_items` returns None for a node whose item the body cannot gather, so `can_take` is False and `enforce` resets. Count it in `rejections_delta` under `INTERACTION_CANNOT_GATHER`.
**Do NOT touch:** capacity rules (TOWN-104), loot and corpse paths.
**Verify:** T5.

### Step 5 — Docs and pins
**Files:** `docs/mechanics/03_economic_laws.md` section 3, `docs/guidelines/intentional_divergences.md` (next free number, class Enforced), `docs/mechanics/content_usage_matrix.md` if it lists species traits, the tests in test_plan.
**Change:** State the rule; add the parity row at the milestone, not here.
**Verify:** docs validators; `make knowledge-index-update`.

## Scope Guards
No diet change, no tools or tool requirements, no new meat nodes, no change to loot or hunting, no HarvestSystem cleanup, no errand edit.

## Dependency Map
1, then 2, 3, 4 in any order, then 5. Rebase on PR #1424 if it lands first.

## Acceptance Criteria Map
| AC | Steps | Test |
|---|---|---|
| No harvest goal without the capability; kept with it; no species name in the scorer | 1, 2 (subject to Q1) | T1, T2 |
| Before and after numbers re-measured on seeds 44 and 45 | after merge-ready, host slot from rpg-planner | T7 |

## Design-fit review
Triggered: no new durable field, but a shared predicate used across goals, world providers, the engine arrival step and authoritative apply (a shared mechanism and a cross-domain seam). Run architecture-reviewer in design-fit mode on this plan before code.

## Anti-Drift Notes
- Traits merge into compiled bodies' `identity.traits` (`archetype_factory.py:225`), so state hashes and golden replays may move for the six declaring kinds. Report it; do not re-anchor without a ruling.
- Use one predicate everywhere; a second copy of the rule is the failure mode.

## Unresolved Questions
- Q1: food by diet, materials by trait (recommended), or one trait over all gathering as the ticket's AC reads? Under the second, small_plant_eater must declare it and still cuts wood.
- Q2: troll and dragonkin lose materials gathering. Confirm, or declare the trait for either.
- Q3: keep "unknown species is not gated" (recommended, matches diet), or refuse as `keeps_coin` does? Refusing means editing fixtures with kinds like "hero" in many tests, TOWN-010's among them.
