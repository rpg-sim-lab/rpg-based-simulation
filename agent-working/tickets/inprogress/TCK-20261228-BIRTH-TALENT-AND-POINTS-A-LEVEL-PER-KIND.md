---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND
phase: inprogress
date: 2026-12-28
tags: []
---

# TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND

## Title
A body is born with a talent, and takes after a parent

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
files 24; src 150-300; layers 4; one pull request, three worker runs

## Request Summary
Part 5a of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, T1 (#1093 8138986648, 8138898721).

## Scope
1. Five ranks as rows: common 600, promising 250, gifted 110, excellent 35, legendary 5 of 1,000; 0, 1, 2, 3, 5 extra points a level.
2. (Points a level per kind: moved to TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE, which goes first.)
3. A child takes after one parent, the better one in 7 of 10; half the time that rank, else one lower; the better of that and its own roll. Legendary is only ever rolled: such a parent hands on excellent.
4. The potential score is calculated for the page and the report; nothing stores it and no creature reads it.
5. The birth names the rank.

## Out of Scope
Birth traits (5b); what elders see in a child.

## Acceptance Criteria
- For results by kind in the daily report, the rank stands on the body row of the review record; an event name alone gives only one total (testing-planner, 2026-12-28).
- Two parents and three children: the ranks follow the family rule; same seed, same ranks.
- A higher rank of the same kind and level has placed more points.
- No decision reads the rank or the potential score.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (done before)
- TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE (goes first)
- TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE (5a and 5b replace its attribute, aptitude and inheritance scope)
- TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES

## Related Docs
docs/plans/systemic_world/character_building_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
src/core/birth_gift.py (new); src/content_semantics/birth_talent.py (new); the makers of bodies; src/world/births.py; src/engine/level_up_choice.py; src/engine/checkpoint_fields.py; the campaign survivor record; the review record and its page

## Assumptions / Open Questions
None now.

## Durable state, lifecycle and clocks
The birth gift record: its six never-read multipliers go, the rank takes their place. Written once at birth. An old checkpoint loads as common.

## Problem
Every body of a kind has the same future. The birth gift record that exists holds six numbers nobody reads.

## Approach
The roll has its own seeded sub-id from the world's seed and the body's number.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
**Run 1** (plan step 2, the rule alone). `BirthGift(rank)`, the `birth_talent` settings block (`progressionsettings.v6`) with its load refusals, and `src/progression/birth_talent.py`; nothing calls the module yet. Draws: `Domain.PROGRESSION`, tick 0, the body's number, sub ids 4096 (own roll), 4352 (which parent), 4608 (keeps the rank), an `IntEnum` because they are identifiers. `potential` takes the kind's points and the general points as numbers: the registry layer contract forbids `progression -> engine`.

**Run 2** (steps 3 and 4 without the clean-up). `LifecycleComponent.birth_gift` and `PregnancyState.father_gift` take the two profile fields' places, with `FieldRule` rows (`replaces`; an old profile becomes None). Restore refuses a saved rank with no row (`check_birth_gifts`, `UnknownBirthRankError`). `with_birth_gift(body, gift)` is the one setter. `NewbornBirth` carries one `gift`, which `_birth_at_term` works out with `child_gift` for the child's number. `_fallback_genetics`, `_combined_genetics`, `LifecycleUpdate.genetic_profile_set` and the two `birth_record` profile parameters are gone. Three allowed import edges removed from the layers baseline.
- Still using `GeneticsSystem`: only its own module, the `src/systems/genetics.py` shim and their tests (run 3 removes them). The mechanism row `genetics_aptitude` still names it (run 5).
- Left to run 3: `test_reproduction_cohort_seeding_corpus.py` still reads `genetic_profile` (extra slow, so no kit shows it).
- The births test sets the three draws per child itself (a stand-in generator in the rule module), because a draw cannot be worked out by hand from the hash.
- As with the `refused_tick` rename, a canonical dict cached inside an old pickle keeps the old key until that body is replaced.

**Run 3** (the family scene and the clean-up). `test_a_child_takes_after_a_parent.py`: two litters of three through the kernel's births check, the ranks worked out by hand, with a control without gifts on the parents. `GeneticsSystem` and the tests of its functions are gone; `GeneticProfile` stays for old saves, the skill scaling stays. The `genetics_aptitude` row names `child_gift` and `own_gift`. The cohort corpus test asserts the child's rank and keeps its old name, which `tools/test_architecture/slow_known_reds.yaml` matches (not run here: extra slow).
- Still naming the old system: docs (chapter 01, the lifecycle systems contract), `docs/parity_ledger` entries not checked, a docstring in `test_mechanism_state_caller_check.py` (history) and one in `test_calamity_magical_demonic_reproduction.py`.
- The code health check passes (0 new); it lists rows as gone or improved, and the baseline file was not edited.

**Run 4** (step 5, stopped with a question). Every maker of ruling 7 now ends in `with_birth_gift`, and `EntityCarryForward.birth_rank` carries a survivor's rank. The builder stopped on the layer contract: the world compiler and the spawner may not import `src/progression`. The planner moved the rule and its test to `content_semantics`, beside the personality rule that had the same need, and `UnknownBirthRankError` to `src/core/birth_gift.py`.

**Run 5** (steps 6 and 7 without the page, stopped with a question). `choose_level_up_growth` adds `extra_points` of the body's gift to the points it places; scene `test_a_gifted_body_grows_faster_than_its_brother.py`, written before the effect but not run (the light check does not run mechanic scenarios), so it was not seen red. The birth event names the rank (`talent`). The body row carries `talent` and `potential`. The import contract refused observability reading `level_points` from the engine, so the planner moved that function to `src/content_semantics/level_points.py`; `potential` now takes the species. A guard test lists who may read a rank. The mechanism row `genetics_aptitude` is `done`.

**Run 6** (the review page and the documents). The page keeps the body row's `talent` and `potential` beside `kinds` and shows "birth talent <rank>, potential <score>" for the chosen body. The line is left out for an old file, and also for a body whose `talent` is null. Documents: chapter 01 ("Birth talent" replaces the inheritance section), chapter 05, the progression and lifecycle contracts, entities, the review record's rows, divergence 2.333.
- Not checked: the frontend tests (two added, never run) and the type check, because this worktree has no `frontend/node_modules`.
- Left in documents: the lifecycle contract's skill-scaling part and its source list still name the genetics file (the skill formulas are there); the Aptitudes section of the entities document describes a `+2` level-up on all nine attributes, which is older than this change; the parity ledger was not touched.
- testing-planner still has to be told the two row keys, `talent` and `potential`.

## Test Summary
Queued check not yet seen.

**Run 7** (the finished talent on today's game, where a body places all its points on six attributes).
- The brothers scene counts all six open attributes and sets all six aptitudes to 1.0. The points a level are unchanged by this (human 12, wolf 11, gifted two more).
- Checkpoints: a canonical dict saved inside an old lifecycle record still held `genetic_profile`; the restore now drops that cache, so it is rebuilt from the fields (this replaces run 2's note on the cached dict, for checkpoints).
- `test_checkpoint_schema` treats `birth_gift` as a rename in place, not as an append, and knows `PregnancyState`; `test_checkpoint_group_fields` lists the two new rows.
- `src/core/birth_gift.py::BirthGift` is bound to `genetics_aptitude`, so the count of unbound files does not grow; the completeness pin goes from 55 bound and 0 unbound to 54 and 1, because the file left of the old genetics system implements no mechanism; the atlas badge was regenerated. The tuning literal allowlist lost the row of the removed `_WORLD_SEED_COMBO_STRIDE`; the baseline is untouched.
- Every maker of a body still gives the four combat arguments and a birth gift.
- The birth event now names the talent, so the recorded sample of the event extractor moves in one row (the birth on spawn); the new digest is the one the queued run produced, under both hash seeds.
- The fingerprint (proof digest) tests are left as they are (rulings, run 1 item 10).

## Files Changed
- Run 7: `src/engine/checkpoint_fields.py`, `registries/mechanisms.yaml`, `docs/brainstorm/rpg_feature_atlas.html`, `tests/architecture/tuning_literal_allowlist.yaml`, `tests/unit/engine/test_checkpoint_{birth_gift,group_fields,schema}.py`, `tests/mechanic_scenarios/test_a_gifted_body_grows_faster_than_its_brother.py`
- `src/core/birth_gift.py`, `src/content_semantics/birth_talent.py` (new)
- `src/content/settings_schema.py`, `src/content/progression_settings.py`, `src/content/matrix_settings.py`
- `data/content/progression/progression_settings.yaml`
- `tests/unit/content_semantics/test_birth_talent.py` (new)
- Run 2: `src/core/{state,pregnancy,builder}.py`, `src/core/update_models/body.py`, `src/engine/{checkpoint_fields,scenario_checkpoint,patches}.py`, `src/entities/archetype_factory.py`, `src/world/births.py`
- Run 2: `codebase/structure/{importlinter.toml,import_layers_baseline.txt}`
- Run 2 tests: `tests/unit/engine/test_checkpoint_birth_gift.py` (new), `tests/unit/core/test_birth_record_world_seed.py` (removed), and the tests that build a pregnancy, a birth or a profile

- Run 3: `src/systems/genetics.py`, `src/systems/lifecycle_systems/genetics.py`, `registries/mechanisms.yaml`
- Run 3 tests: `tests/mechanic_scenarios/test_a_child_takes_after_a_parent.py` (new), `tests/unit/progression/test_genetics.py`, `tests/unit/core/test_md5_ids_are_not_for_security.py`, `tests/refactor/test_public_facades.py`, `tests/simulation_quality/test_reproduction_cohort_seeding_corpus.py`

- Run 4: `src/{worldbuilding/compiler,entities/archetype_factory,worldassembly/entity_spawner,systems/world_systems/generator}.py`, `src/domains/campaigns/{runner,state,orchestrator,survivor_rebuild}.py`
- Run 4 tests: `tests/unit/world/test_every_created_body_has_a_birth_gift.py`, `tests/unit/domains/campaigns/test_carry_forward_birth_gift.py` (new), `tests/unit/world/test_births.py`

- Run 5: `src/content_semantics/{level_points,birth_talent}.py`, `src/engine/level_up_choice.py`, `registries/mechanisms.yaml`, `src/observability/{lifecycle_payloads,review_record_rows}.py`, `docs/event_ledger/entity.yaml`
- Run 5 tests: `tests/unit/content_semantics/test_birth_rank_readers.py` (new), `tests/mechanic_scenarios/test_a_gifted_body_grows_faster_than_its_brother.py` (new), `tests/unit/observability/test_meals_births_and_deaths_as_events.py`, `tests/unit/observability/test_review_record.py`

- Run 6: `frontend/src/lib/reviewRecord/record.ts`, `frontend/src/review/ReviewApp.tsx`, `frontend/src/test/ReviewApp.test.tsx`
- Run 6 docs: `docs/mechanics/{01_entity_anatomy,05_world_evolution,attribute_progression_contract}.md`, `docs/simulation/lifecycle_systems_contract.md`, `docs/core/entities.md`, `docs/observability/review_record.md`, `docs/guidelines/intentional_divergences.md`

## Completion Summary
Not started.
