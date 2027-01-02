---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR
phase: inprogress
date: 2026-12-28
tags: []
---

# TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR

## Title
A body is born with none to three traits

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 20; src 150-250, minus the old way; layers 3; one pull request, two worker runs

## Request Summary
Part 5b of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, T2. The last part: its scene carries the milestone's finish line.

## Scope
0. (Taken out 2027-01-01 as TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE, the first part of TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC; not done here.) Founders of compiled worlds get the traits of their archetype, which only spawned bodies have today, and Fireball then requires a feeling for magic beside wits.
1. A trait is a data row: what it changes, chance to appear (3 in 100), chance to be handed on (30 in 100), kinds it is for (empty = all). At most one trait per stat, at most three a body.
2. The first four: strong arms +10% attack, thick hide +25% defence, thin skin -25% defence, big frame +15% health.
3. Their own small list, apart from the catalogue that says what a kind is.
4. The birth names the traits.
5. The five pairs of brothers grown to level 10, and one pair fighting the same enemy.

6. The old second way in which a trait changed a stat goes (`Tough`, `Strong` in the derivation, `Quick` in the blow settings): no body ever gets one of them, and a stat is changed by a trait in one way only.

## Out of Scope
More traits; a trait whose stat has no reader.

## Acceptance Criteria
- Of five pairs of brothers at level 10 at least three are 10% apart in full health or in the strength of their blow; the five pairs are reported apart from the daily population number.
- The brothers' fight records how they BEHAVE differently (skills used, steps back, running, grazes, when they leave), not only stats (owner, 8142743587).
- A body with the trait and its twin without it differ in exactly that stat.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND (goes first)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (goes first; it leaves Fireball on wits alone)
- TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE

## Related Docs
docs/plans/systemic_world/character_building_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
src/worldbuilding/founder_content.py; src/core/birth_gift.py; src/progression/birth_talent.py; src/progression/leveling.py; data/content/progression/

## Assumptions / Open Questions
None now.

## Durable state, lifecycle and clocks
A short list in the birth gift record, written once at birth. An old checkpoint loads with none.

## Problem
Nothing makes one body special for life.

## Approach
One line for each bonus in the one order of bonuses; no second place multiplies the same stat.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Run 1 of 2 (plan steps 1 and 2, the record). No trait changes a stat yet; `Tough`, `Strong`, `Quick`, the page and the birth event are as before.

- The seeds and the pair rule (`tests/helpers/brother_pairs.py`) were committed before any code (d889d570825): the pairs alternate human and goblin, because a wolf litter is 4 to 7 and never 2; the staged parents carry no birth gift, so the brothers differ only by what each was born with.
- The digest is `flat-sha256-v14` (a birth gift holds `traits`). The fixture values did not move (no fixture body holds a gift); the tests that name the scheme were edited by hand.
- `require_known_rank` became `require_known_gift`, which refuses an unknown rank (`UnknownBirthRankError`) or trait (`UnknownBirthTraitError`).
- `child_gift` takes the parents as one pair `(mother's, father's)`: a sixth parameter failed the code health check.
- `progressionsettings.v7`: `birth_traits` and `most_traits` are required keys; a trait's unknown kind is refused at catalog load (`check_trait_kinds`).


Run 2 (plan steps 3 to 5). The tuning-literal row of run 1 is added (ruled `not_tuning`).

- The old way is gone: `Tough`, `Strong`, `Quick`, `trait_graze_chances` and every `traits` argument. A body whose identity holds the words has the stats of one without them; an old blow settings file is refused.
- A share is taken by `with_shares` (`src/core/derived_stats.py`, refuses two shares on one stat) for the pairs of `trait_shares` (`birth_talent.py`), in two places: `get_effective_stats` (after gear, before wounds and scars; keyword `shares`) and `with_birth_gift`. Health is rounded half up by `whole_health`. The apply and the survivor rebuild hand the shares in.
- The birth event and the review record's body row carry `traits`; the page shows them beside the talent; the potential adds their scores.
- After the two readers (fresh review, design check on the finished code): `require_known_gift` refuses two traits on one stat; a test reads every call of the derivation in `src` and wants its `shares`; the species round trips see traits again (the module fixture had switched them off for the whole file).
- The guard on the gift's readers names the apply (a reader) and `trait_shares` (a rule caller: the apply, the survivor rebuild).

## Test Summary
Run 1, queued jobs on 195018a573: q1715 5,560 passed, mypy 0. q1716 7,114 passed, 4 skipped, 4 failed, mypy 0. Three of the four are the checkpoint rule lists, fixed after it in 16191495e6 (re-run in the run report). The fourth, `test_no_new_tuning_literals_in_decision_paths`, is open: `_TRAIT_DRAW_STRIDE = 256` needs a ruling from rpg-planner and a row in `tests/architecture/tuning_literal_allowlist.yaml`.

Run 2, health check and import contracts clean after steps 3, 4 and 5. Queued: q1724 (540c218250) one failure in a new test, fixed; q1725 the twin scene red before the code, as planned; q1731 (b2f9163eb4) mypy 0, 6492 passed, 18 failed; q1732 (b2f9163eb4) result not read. The 18 of q1731, open:
- `test_birth_trait_shares.py`, survivor rebuild, 4 cases: wrong expectation in the new test (the rebuild starts from default bases); rewritten after the job, not yet run.
- Compiler full-context (defence 18.75 = 15 x 1.25, thick hide) and scenario staging (attack 26.4 against 24.0, strong arms; the added and compiled body differ by id, so by draw): seen to be a carried trait.
- Not yet confirmed as a carried trait, say what each shows before changing it: attack-and-defence fractions generator test; 5 in `test_species_base_stats_preserved.py` (its round-trip and from-scratch helpers pass no `shares`); 2 in `test_archetype_entity_factory.py`; boss gate tier 5; 3 in `test_difficulty_scaling.py`.

Frontend tests of the review page were not run (no allowed command for a worker).

Run 3 (steps 6 and 7).

- The red tests are mended: q1737 showed 16 red, q1739 (f055196d13) 121 passed. Tests of other rules use `tests/helpers/no_born_traits.py`; the round trips pass the body's own shares; two survivor cases were float noise in the new test.
- A rebuilt survivor starts from the default bases (100 health, 10 attack, 5 defence) because its carry-forward record holds no bases, as before this change; it loses its kind's own base numbers.
- Finish line, q1740 (563b962e3a): **4 of 5 pairs apart** as grown, 5 of 5 by the placing alone; **50 pairs: 47** as grown, 45 by the placing alone. Both scene tests passed; the fifty-pair test hit the per-test time limit and now carries `extra_slow`. The five pairs (q1745, 243fd67788; the same numbers as q1740):

| seed | kind | first brother | second brother | as grown | placing alone |
|---|---|---|---|---|---|
| 20000 | human | promising -; str16 agi39 vit24 end21 spi9 per8; hp 159; atk 18 | promising -; str19 agi26 vit44 end13 spi9 per6; hp 195; atk 19.5 | 22.6% APART | hp 154/182 atk 18/19 18.2% APART |
| 40000 | goblin | promising -; str39 agi24 vit10 end22 spi10 per3; hp 71; atk 29.5 | gifted -; str22 agi30 vit22 end15 spi12 per16; hp 92; atk 21 | 40.5% APART | hp 66/83 atk 28.5/18 58.3% APART |
| 60000 | human | excellent -; str42 agi24 vit21 end29 spi8 per11; hp 157; atk 31 | common -; str38 agi11 vit26 end20 spi10 per3; hp 162; atk 29 | 6.9% not | hp 146/162 atk 26.5/29 11.0% APART |
| 80000 | goblin | gifted -; str37 agi19 vit25 end17 spi8 per11; hp 99; atk 28.5 | common -; str42 agi9 vit13 end17 spi11 per7; hp 75; atk 31 | 32.0% APART | hp 90/75 atk 26.5/31 20.0% APART |
| 100000 | human | common thin_skin; str40 agi15 vit11 end27 spi4 per11; hp 136; atk 30 | gifted -; str20 agi20 vit40 end17 spi17 per12; hp 189; atk 20 | 50.0% APART | hp 136/176 atk 30/18.5 62.2% APART |

- The fights of the pair that differs most (seed 100000, human), same wolf: both won, neither stepped back or left, both used `power_strike`. Brother 1: 11 blows for 281 (2 power strikes), took 5 for 65, done at tick 138 with 72 health. Brother 2: 19 blows for 267 (3 power strikes), took 8 for 61, done at tick 204 with 132 health. There is little difference in behaviour. Grazes are not counted apart, and a choice between two enemies is not in the scene.
- The scene grows a brother by one level-up and one apply, not by a staged kill, and makes him an adult for the fight.
- TCK-20261207-COGNITION-C1: this change solves it only in part (birth traits); curiosity, drive, loyalty, `physique_band` and `attribute_bias` stay open.

## Files Changed
Run 2 (steps 3 to 5): `src/` (`progression/leveling.py`, `engine/rpg_depth.py`, `engine/apply.py`, `engine/checkpoint_fields.py`, `domains/campaigns/survivor_rebuild.py`, `content/blow_settings.py`, `content/settings_schema.py`, `core/builder.py`, `core/derived_stats.py`, `content_semantics/birth_talent.py`, `observability/lifecycle_payloads.py`, `observability/review_record_rows.py`); `data/content/combat/blow_settings.yaml`; `frontend/src/` (review record and page); `docs/` (attribute contract, chapters 01 and 02, review record, event ledger); `tests/` (tuning allowlist row, changed unit tests, twin scene, `test_birth_trait_shares.py`).

Run 1: `data/content/progression/progression_settings.yaml`; `src/content/` (`progression_settings.py`, `repository.py`, `settings_schema.py`); `src/content_semantics/birth_talent.py`; `src/core/birth_gift.py`; `src/domains/campaigns/` (`orchestrator.py`, `runner.py`, `state.py`, `survivor_rebuild.py`); `src/engine/` (`checkpoint.py`, `checkpoint_fields.py`); `src/entities/archetype_factory.py`; `src/perf/benchmark_record.py`; `src/systems/world_systems/generator.py`; `src/world/births.py`; `src/worldassembly/entity_spawner.py`; `src/worldbuilding/compiler.py`; tests under `tests/helpers`, `tests/mechanic_scenarios`, `tests/unit`.

## Completion Summary
A body is born with none to three of four traits (strong arms, thick hide, thin skin, big frame), each a data row with its chance to appear and to be handed on. Its share is taken once, after gear and before wounds, by one shared step. The old words Tough, Strong and Quick change nothing any more. The finish line is passed: 4 of 5 brother pairs are at least 10% apart at level 10, 47 of 50 in the larger count; most of it comes from how each places its points, a trait is rare. In the staged fight the brothers behave alike and differ in length and cost of the fight; grazes are not counted apart.
