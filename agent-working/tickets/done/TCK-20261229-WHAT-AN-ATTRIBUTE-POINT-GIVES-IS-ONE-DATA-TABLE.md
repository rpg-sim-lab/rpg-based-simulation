---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE

## Title
What an attribute point gives is one data table

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 16; src 100-250; layers 3

## Request Summary
Approved by the owner on 2026-12-29 (#1093 8171585807, page "The nine attributes", version 2): everything a point gives is a number in one data table, so it can be tuned without code. This change moves today's numbers there and alters no result.

## Scope
1. One content file with a row per use: attribute, what it changes, how, and for "adds" the amount per point, where counting starts and the most it may add.
2. Today's uses in combat stats move there: health from vitality and endurance, attack from strength, defence from vitality, dodge from agility.
3. A wrong name or number stops the load with a message that names file and row.

## Out of Scope
New uses and new numbers: magic, quickness, grazing, stamina, carrying, sight and the shares of time come with their own changes, each as rows. The limits of thought (plans, leads, worries) stay in code until intelligence and wisdom open.

## Acceptance Criteria
- [x] Two worlds of two seeds each give the same state hash at the end before and after.
- [x] Changing an amount in the file changes the body, without code. A test does it for every field of a row.
- [x] An unknown attribute, unknown target, unknown way, a repeated pair, two ways for one target or a limit whose sign goes against the amount stops the load.
- [x] No amount per point for these four stats is left in code.
- [x] The PR body says that no result changes.

## Related Tickets
- Builds on TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS.
- TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE, TCK-20261228-RUNNING-COSTS-BREATH, TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE and TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS add or move rows.
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
Mechanics Bible 01 (derived combat stats) and 02 (damage formula), the damage formula contract, the attribute progression contract.

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE/`

## Related Code Areas
The derivation of combat stats, the blow choice, the damage sum, the builder.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new state. Content, read at load.

## Problem
The amounts per point are written in code, in several places, so balance needs a code change.

## Approach
One content family; the one home of attribute terms reads it.

## Revert Path
Revert the PR; no save is touched.

## Implementation Notes
- The table is `data/content/progression/attribute_uses.yaml`, one record of rows. Amounts are today's; all count from 0, none has a limit.
- A wrong row raises `AttributeUsesError` (file, row number and pair) in every load, strict or not, as the two other typed content refusals do. A missing table raises it at first read.
- "Two ways for one target" cannot come through a load while only `adds` has a word (another word stops the load as unknown); the check is tested by itself.
- Health is rounded to six decimals before it is cut to a whole number, so a later amount such as 0.1 cannot lose a point to float noise. Today's values are exact either way.
- `spawn_combat_stats_are_final` takes the rows as a required argument; the eight makers pass the warmed catalog's.
- `registries/mechanisms.yaml`: the new reader is bound under `derived_stats`, so the unbound-file count does not move.
- Bible 01 and the attribute progression contract no longer show attack and defence cut to whole numbers in the formula blocks edited here (the rule changed in the fractions ticket).

Planner's reviews, 2026-12-29: the design check of the finished code fits, with notes for the next changes (the first new way of counting brings its own row class and a branch that refuses an unknown word; the stamina change removes the old five a point from code). A fresh review found nothing that must change; taken in: a lost space and the empty start of a message about the whole table. Left as it is: a missing table stops at the first body made, not at the load, like its sibling settings. Seen, older: an unused action that spends a point gives other amounts written in code.

## Test Summary
- Same hash before and after : q1097 (before) and q1098 (after), two worlds, two seeds each, 2400 ticks: all 48 compared states are identical.
- A changed amount changes the body, every field: `test_each_field_of_a_row_changes_the_derived_body` (`how` has one word, so another one is covered by the load test), `test_most_is_the_most_a_row_adds`, `test_points_below_the_start_add_nothing`.
- Wrong rows stop the load: `test_a_wrong_row_stops_the_load_naming_file_and_row`, `test_two_ways_for_one_target_are_refused_naming_the_row`, `test_a_catalog_without_the_table_names_the_file`.
- No amount per point left in code: `test_the_shipped_rows_give_todays_formulas_at_every_height` (1 to 99), `test_every_stat_profile_comes_back_after_a_derivation`.
- The PR body sentence: the planner's.

All in `tests/unit/content/test_attribute_uses.py`; q1156: 2,605 passed, mypy 0.

## Files Changed
- `data/content/progression/attribute_uses.yaml` (new)
- `src/content/attribute_uses.py` (new), `settings_schema.py`, `repository.py`, `matrix_settings.py`
- `src/core/derived_stats.py`, `builder.py`; `src/progression/leveling.py`
- `src/systems/world_systems/generator.py`, `src/worldassembly/entity_spawner.py`, `src/entities/archetype_factory.py`, `src/worldbuilding/compiler.py`
- `tests/unit/content/test_attribute_uses.py` (new); `tests/unit/progression/` (three files), `tests/unit/engine/test_wear.py`
- `docs/mechanics/01_entity_anatomy.md`, `attribute_progression_contract.md`, `content_usage_matrix.md`
- `registries/mechanisms.yaml`

## Completion Summary
What a point in an attribute gives is a row in one data file, read by every place that builds or levels a body. No result changes.
