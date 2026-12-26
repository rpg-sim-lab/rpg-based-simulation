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
Plan v2 (rpg-planner's rulings). Food is unchanged: a body takes a food item from a node when its diet eats it (`src/engine/appraisal.py:61-77`). Any other item (wood, ore, herb) is taken only by a kind that declares the existing trait `tool_user`: handling tools is what cutting, digging and picking needs. No new trait, word or trait list. One predicate, read where a node is chosen and again at authoritative apply. No kind or role is named in src.

## Rulings (rpg-planner)
> 0. No new trait. The six kinds you list are exactly the ones that declare tool_user today, and handling tools is what cutting, digging and picking needs. Read tool_user in your one predicate. No new word, no trait list, state hash or replay moves. A fantasy kind that gathers without tools gets its own property when one exists; then only the predicate changes. If you find tool_user read elsewhere in src with another meaning, tell me before you code. 1) Food by diet, materials by the trait; I accept that AC1 is worded wider; write the split into the ticket's AC with this ruling. 2) Troll and dragonkin: no. 3) Unknown species ungated, as diet. Also drop the AC on re-measuring seeds 44 and 45 (no full-world runs before a merge, #1093 8024911069). Divergence number 2.305. Scene: a wolf and a human beside the same wood node, both after a visit; the human gathers, the wolf does not and goes on with something else instead of standing there. Control: the wolf's species with the trait. Watch: wood and ore taken by animals falls to none, and wolves' time with no goal. Wrong if a tool user stops gathering.

## `tool_user` reads (grep of src and data)
- src: no code reads it. The one mention is the description of `intelligence_tier` (`src/content/schema.py:264`): species tiers are authored "anchored via tool_user presence". An authoring convention, not a read.
- src reads trait lists generically (role `compatible_traits` in `worldbuilding/reachability.py` and `content/validator.py`; trait-id checks). None names `tool_user`.
- data: `roles.yaml` `compatible_traits` uses it for role eligibility; `body_models.yaml` lists it on body models, including `large_humanoid`, which troll uses although the troll species does not declare it. Body model traits are not merged into a body's traits.
- So the predicate reads the species' `natural_traits`, never body model traits.

## Property and who loses gathering
`tool_user` as already authored in `natural_traits` (`data/content/living/species.yaml`), read through the catalog as `keeps_coin` does (`src/engine/serves.py:23-27`). No content change.

| Species | Diet (body model) | Materials today | After | Food from nodes |
|---|---|---|---|---|
| human, goblin, orc, elf, dwarf, lizardfolk | plant, meat, prepared | yes | keeps | unchanged |
| troll | plant, meat, prepared | yes | loses | unchanged |
| dragonkin | meat | yes | loses | none exists (no meat node) |
| wolf | meat | yes | loses | none |
| spider | meat | yes | loses | none |
| small_plant_eater | plant, graze | yes | loses | keeps graze and plant |
| undead | [] | yes | loses | none |
| slime | [] | yes | loses | none |
| spirit | [] | yes | loses | none |

Why food stays on diet: `small_plant_eater` feeds only by taking graze from nodes and has no tools.

## Unknown species
A body whose kind is not in the species catalog keeps today's behaviour, as the diet gate does (`appraisal.py:61-77`): compiled worlds refuse a body with no species (`worldbuilding/diet_declaration.py`). The two allowlisted kinds (`src/core/species.py`, world_boss and magical_demonic_entity, both behind OFF flags) fall here.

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
It goes on with something else; it does not stand there. Nothing is gathered. No INTERACT task, no harvest project, no material blocker. A visit (PR #1424) ends ARRIVED as it does now and the next decision runs. If an objective pointed at the node, it ends ABANDONED / `ProjectEnd.WAY_CLOSED`, the existing end for an arrived-and-closed way. It may remember the node.

## Steps

### Step 1 — Predicate
**Files:** `src/engine/appraisal.py`
**Change:** Add `can_gather_item(entity, item_id) -> bool` beside `can_eat_item`: if `food_hunger_recovery(item_id) > 0` return `can_eat_item`; else look up the species with `get_kind_properties(species_of(entity))` (`behavior_consumers.py:94-98`); species None returns True; otherwise `tool_user` is in `natural_traits`. Read the species catalog, not `identity.traits`. A kind that gathers without tools later gets its own property, and only this predicate changes.
**Do NOT touch:** content (traits, species, diets, body models).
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
**Files:** `docs/mechanics/03_economic_laws.md` section 3, `docs/guidelines/intentional_divergences.md` (class Enforced; number 2.305), `docs/mechanics/content_usage_matrix.md` if it lists species traits, the tests in test_plan.
**Change:** State the rule; add the parity row at the milestone, not here.
**Verify:** docs validators; `make knowledge-index-update`.

## Scope Guards
No diet change, no tools or tool requirements, no new meat nodes, no change to loot or hunting, no HarvestSystem cleanup, no errand edit.

## Dependency Map
1, then 2, 3, 4 in any order, then 5. The visit scene (T6) needs the errand step, PR #1424, which is not in origin/main (open, not merged, checked 2026-12-26): rebase on it once it merges.

## Acceptance Criteria Map
| AC | Steps | Test |
|---|---|---|
| Materials only for a `tool_user` kind; no species name in the scorer | 1-4 | T1-T5 |
| Food by diet | 1 | T1, T2 |
| Wolf and human scene | 1-4, PR #1424 | T6 |

## Design-fit review
Triggered: no new durable field, but a shared predicate used across goals, world providers, the engine arrival step and authoritative apply (a shared mechanism and a cross-domain seam). Run architecture-reviewer in design-fit mode on this plan before code.

## Anti-Drift Notes
- No content or durable-state change, so state hashes and replays should not move from declarations. A golden that moves is a behaviour change: report it, do not re-anchor without a ruling.
- Use one predicate everywhere; a second copy of the rule is the failure mode.

## Unresolved Questions
None. No full-world run before the merge (#1093 8024911069).

## Deviations (implementation, 2026-12-26)
- Step 3: the arrival check calls `interact_target_unavailable` (through `_cannot_gather`) instead of reading the node in `tactical_objective`, so the true-map lookup allowlist needs no new entry. The cannot-gather reason is returned before the depleted one.
- Step 2: the material gate is in `selected_lead` and `_material_wanted`; `known_node_of` and `told_area.py` are unchanged.
- T6: per rpg-planner, the scene is on main alone, without a visit: both bodies start beside the node.
