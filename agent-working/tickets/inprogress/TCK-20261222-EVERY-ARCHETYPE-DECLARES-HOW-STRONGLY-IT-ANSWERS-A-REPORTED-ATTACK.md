---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK
phase: inprogress
date: 2026-12-22
tags: [cognition]
---

# TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK

## Title
Every archetype declares how strongly it answers a reported attack

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 5; src 0-50; layers 1

## Request Summary
Filed by rpg-planner on rpg-designer's ruling T3 (2026-12-22). Town defence step A (TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT) gives `defend_weight` to six town and hero archetypes. Every other archetype has 0, so mages, rangers, druids, dwarven hunters, bandits, goblins, orcs and lizardfolk never help their own. That is a scope limit of step A, not a rule that only the town defends itself (kinds are equal, only properties differ: #715 7074277591).

## Scope
- Give every archetype in `data/content/entities/entity_archetypes.yaml` a declared `defend_weight`; values from rpg-designer.
- Measure it alone, after step A has landed: answers and deaths per faction and archetype.

## Out of Scope
- New relationship rows (town_council has none to arcane_circle, dwarven_mine_clan or spirit_court; it does have `town_council_to_forest_wardens`. hero_guild has no row toward any faction). That is separate content work.
- Any change to the scoring or to the report record.

## Acceptance Criteria
- [ ] The owner has accepted the values. They make raiders reinforce each other, so this is an owner ask via the lead before any code.
- [x] Every archetype declares a weight, and a load check or test refuses a missing one.
- [ ] A scenario shows a raider answering an attack on its own faction; a control with weight 0 does not.
- [ ] The PR lists the values and their reach in tiles; the effect on town and raider deaths is read from the daily batch on main after the merge (rpg-planner, #1093 8024911069).

## Related Tickets
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK/plan.md
- agent-working/stored_artifacts/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK/design_fit_reply.md

## Related Code Areas
- data/content/entities/entity_archetypes.yaml
- src/content/schema.py

## Assumptions / Open Questions
- By arithmetic against the winner floor of 20 (nothing was run), weight 0.1 peaks at a score of 10, so workers, merchants and healers never answer. The designer decides whether that stays.

## Durable state, lifecycle and clocks
No new state: one data field per archetype.

## Problem
Only the town and the hero guild defend their own; raiders and the other peoples never do.

## Approach
Data only: declare the weight on every archetype and measure it alone.

## Revert Path
Revert the PR; the undeclared archetypes go back to 0.

## Implementation Notes
- Plan steps 1 and 2 only. Step 1: 24 `defend_weight` lines added in `entity_archetypes.yaml`; the six town values are untouched.
- Step 2: the schema field is required, and `_schema_error_text` raises the new `DefendWeightError` (`src/content/repository.py`) for a missing or null value, following `SenseProfileError`. Six fixture records in four test files gained `defend_weight: 0.0`.
- Step 3: `tests/mechanic_scenarios/test_a_raider_answers_for_its_own.py`, a goblin raider and a wolf at their shipped weights, each with a weight-0 control. It runs through `tests/helpers/scenario.py` and asserts the answer and the closest approach, not only the adopted objective.
- Step 4: Bible ch04 section 14 limits updated. No parity ledger edit (STRAT-380 at the milestone). Step 5 (full-world runs) is dropped by rpg-planner.
- The Out of Scope line on `town_council` and `forest_wardens` was checked against `faction_relationships.yaml` and is correct as written.
- Added rule (the help value scales the engage motive when the only reason is that the body struck the holder's own side; design fit: `design_fit_reply.md`): NOT BUILT, stopped on its condition 5f. These arrival paths give no `archetype_id`, so 0-for-no-archetype would stop those bodies defending their own kind: `EntityGenerator.spawn_hero`, `spawn_monster` (live in `world/creature_territory.py`, `world/boss.py`, `world/calamity.py`), `spawn_magical_demonic_entity` and `spawn_goblin` (`src/systems/world_systems/generator.py`); compiled populations whose `compile_context.json` entry has no archetype (`pop_*`, `trading_pop_0`); the classic compile with no context. Births (`build_newborn`, `newborn_archetype`) and risen bodies do give one.
- Disclosed: bodies spawned during play carry no `archetype_id`, so they never answer (rpg-planner files a separate ticket).
- Held divergence text (no entry in `intentional_divergences.md` yet, rpg-planner): "Amends 2.288's 'a body with no defend_weight never answers a report': every entity archetype now declares a `defend_weight`, 0.0 written out, and a missing one is refused at load. Peoples other than the town and the hero guild now answer a reported attack on their own side. A body with no `archetype_id` still never answers."

## Test Summary
Result: no tests run (no host slot), including the new scenario; syntax check and static checks only. Kit: /mnt/data2/rpg-measure/goal-sweep/help_values/help_kit_v1.sh (not run).

## Files Changed
- data/content/entities/entity_archetypes.yaml
- src/content/schema.py
- src/content/repository.py
- tests/unit/content/test_danger_settings.py
- tests/mechanic_scenarios/test_a_raider_answers_for_its_own.py
- docs/mechanics/04_strategic_cognition.md
- tests/unit/content/test_layered_catalog.py
- tests/unit/core/test_catalog_fallback.py
- tests/unit/core/test_registry_bridge.py
- tests/integration/content/test_a_kind_declared_only_in_content_perceives_eats_and_fights.py
- agent-working/stored_artifacts/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK/plan.md
- agent-working/stored_artifacts/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK/design_fit_reply.md
- agent-working/tickets/inprogress/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK.md (moved from todos/)

## Completion Summary
Partial: all 30 archetypes declare a `defend_weight` and a load without one is refused (plan steps 1 and 2). The raider and wolf scenario and the Bible limits are written. No test has been run. The sole-reason scaling rule is not built (stopped on design-fit condition 5f).

## Ruling 2026-12-25
Raiders, goblins and the other kinds rush to help their own as townspeople do; how strongly is a value per kind in data. (Owner, #1093 8067514804.)
