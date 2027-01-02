---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20270102-WOUNDS-HEAL-IN-KINDS
phase: done
date: 2027-01-02
tags: [combat]
---

# TCK-20270102-WOUNDS-HEAL-IN-KINDS

## Title
Wounds heal, in kinds

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3 (data, `src/core/state.py`, saved records)

## Estimate
files 50; src 401+; layers 4

## Request Summary
A hard blow leaves a wound of a kind that fits the blow. It weakens the body until it has healed, sooner with rest, and only a deep one leaves a scar. Owner decision: rpg-private#2 8287635272.

## Scope
- Wound kinds as data rows (bruise, cut, deep wound), chosen by the blow's damage tags and its share of full health, checked at load.
- One saved number on a wound, how far it has healed: one a tick, two asleep or resting.
- A healed wound leaves the list; the stats are worked out again; a scar if the row says so; at most 5 scars, the smallest drops out.
- Old saves, the proof digest, the events `wound_healed` and `scar_gained`.
- Wounded bodies per day by kind in the daily report.
- Chapters 01 and 02, one divergence in place of DEV-005, parity rows, state docs.

## Out of Scope
- Body parts, bleeding, infection, pain, burns, poison, broken legs.
- A healer, a herb, or a goal to nurse a wound.
- Tags on skills; an own attack row for claws and teeth.
- A wound's effect on walking pace: the walking clock has no place for it.
- Any tuning of the first values.

## Acceptance Criteria
1. Each blow from the smallest share in the data on leaves exactly one wound, of the kind its row names; a blow without a fitting tag leaves the default. Data that gives no row or two is refused at load. The words CRUSH, SLASH and PIERCE are gone from the code, except where old saves are read.
2. A wound leaves the body's list after the row's `heal_ticks`, in half that time asleep or resting, at any health, for people and beasts alike.
3. When it leaves, attack, defence and largest health return to full, less any scar. Current health does not change, also when a level-up falls on the same tick.
4. Only a kind with a `scar_share` leaves a scar, and a body holds at most 5; which one drops out is the same in every run.
5. A save from before this change loads, its wounds have a kind from the data and have healed 0 ticks. The proof digest covers the new number and has a new version.
6. `wound_healed` and `scar_gained` are each written once per wound.
7. The daily report shows wounded bodies per day by kind.
8. Chapters 01 and 02, the divergence and the parity rows say what the code does; nothing says wounds are permanent.

## Related Tickets
- TCK-20260824-WOUND-HEALING-DECISION (done): wounds were declared permanent; replaced by this ticket.
- TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK: gave normal attacks their damage tags.
- TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST: changes the same apply and checkpoint files; merges first.
- The creatures-strike delivery (branch rpg-creatures-strike-in-their-own-way): merges first.

## Related Docs
- `docs/mechanics/01_entity_anatomy.md` section 6, `docs/mechanics/02_combat_laws.md` section 5
- `docs/guidelines/intentional_divergences.md` DEV-005
- `docs/parity_ledger/combat_movement.yaml`

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-WOUNDS-HEAL-IN-KINDS/

## Related Code Areas
- `src/engine/combat.py`, `src/engine/rpg_depth.py`, `src/engine/apply.py`, `src/engine/tactical.py`
- `src/core/state.py`, `src/core/update_models/combat.py`
- `src/engine/checkpoint.py`, `src/engine/checkpoint_fields.py`, `src/engine/checkpoint_schema.py`
- `src/content/`, `data/content/combat/`
- `src/observability/extraction/vitals.py`, `src/observability/review_record_rows.py`

## Assumptions / Open Questions
Settled by rpg-designer on 2027-01-01 (the plan's Rulings):
1. Attack and defence lost to a wound keep fractions, and a scar also holds largest health; a deep wound's scar costs at least 1.
2. A blow of exactly 25% wounds (today: more than 25%).
3. A physical skill takes the tags of the normal attack the body would strike with when the blow begins; a magical skill or attack takes the default row.
4. Claws and teeth strike by the fists row, so beasts bruise until their own rows come with TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK.
5. Wounds heal while the body starves, unlike health.

## Durable state, lifecycle and clocks
- `WoundState.healed_ticks`: whole number. Made at 0 with the wound; grown only in the passive apply step; gone with the wound.
- `ScarState.max_hp_penalty`: a fraction; the sum is rounded once. Written once, when the scar is made; gone when the scar drops out.
- Removed: `healed`, `scar_created`, and the update fields `wounds_heal` and `scars_add`, which nothing filled.
- Clock: simulation ticks, 2400 a day, multiplied by the lifecycle cadence.

## Problem
Wounds never heal. Each hard blow weakens a body for life, its kind is a word made from its size in code, and the damage tags on normal attacks are read by nobody.

## Approach
Six steps: the rows; the blow picks the kind; the record and saves; healing; the scene in the real kernel; the daily count with docs and parity. Design-fit review before code: done, fit with notes, ruled on in the plan. World comparison before the merge.
Watch: wounded bodies per day by kind. Wrong if: most fighters are wounded all the time.

## Revert Path
Revert the merge. Saves written after it hold the new fields and are refused by the older build; make them again.

## Implementation Notes
Steps 1 and 2 of plan.md are built (the rows; the blow picks the kind). No new saved field, no healing, no digest change.

Step 1: `data/content/combat/wound_kinds.yaml` is one record of a one-record family (`combat.wound_kinds`) with the three kinds as rows, so the rest factor and the most scars sit in the same file with the same schema and load check. The load check is `src/content/wound_kind_checks.py`.

Step 2:
- `share = min(1, damage / defender max_hp)` is used for the edge, the kind and the severity. Exactly 25/100 now wounds (it did not before).
- A physical skill takes the damage tags of the normal attack the body strikes with, worked out at the strike; a body cannot change its weapon during its own swing. A magical skill and an area blow carry no tags and give the default kind.
- A new wound has `speed_penalty` 0; attack and defence penalties are fractions.
- The two tactical lines read the summed severity of unhealed wounds; scars count in neither. The 0.4 health share of the cover gate and both severity lines are now in `wound_kinds.yaml`: taking the scar bump out would have left a bare 0.4 compare literal that the tuning gate counts as new.
- Six allowlisted numbers left the code and their rows left `tests/architecture/tuning_literal_allowlist.yaml`.
- `catalog fingerprint` changes with the new data; `data/worlds` provenance manifests are not re-resolved (PR #1552 did not either).
- Chapters 01 and 02, the divergence and the parity ledger are step 6.

Step 3 (the record, the save, the digest):
- `WoundState.healed_ticks` and `ScarState.max_hp_penalty` are appended; `healed`, `scar_created`, `wounds_heal` and `scars_add` are gone with their readers. Largest health loses wounds and scars together, rounded once.
- `wound_healed` and `scar_gained` now read the id lists (`wound_healed`: the id was there, is not now, the body lives). Nothing heals until step 4, so neither fires in a run yet.
- Old saves: the two fields of `WoundState` and of `WoundUpdate` are named as removed; an old wound's kind comes from the data by its severity and it has healed 0; its saved penalties stay. An old `healed=True` wound would count again; nothing ever wrote one.
- `wound_kinds.row_of` reads a kind the data no longer has as the default row; step 4 is its first caller.
- Proof digest `flat-sha256-v13`. The pinned fixture holds no wound or scar, so its value is v12's.
- `test_wound_healing_permanence.py` is deleted here, not in step 5: it read both removed things. The parity ledger, event ledger and DEV-005 still name it; step 6 rewrites them.

Step 4 (healing):
- `src/engine/wound_healing.py::heal_wounds` is pure; `apply.py::_passive_wound_step` runs it after the passive health step, on the same "asleep or resting" question.
- The recompute of derived stats is one module function, `apply.py::_recompute_derived_stats`, run after an update and for a healed wound with no update. A healed wound's returned largest health is taken out of a level-up's rise.
- `WoundService.largest_health_lost` is the one rounded sum of wounds and scars; the stats derivation and the healing step both read it.
- "A deep wound's scar costs at least 1" follows from the data (0.3 of a wound of at least 5); there is no clamp in code.
- The registry's `trauma` note now says that wounds heal and scars are made (repairs after review).

Step 5 (the scene, `tests/mechanic_scenarios/test_wounds_heal_in_kinds.py`):
- Small `heal_ticks` are given to the reader `src.content.wound_kinds.wound_kinds`: a kernel warms its own catalog, so a patched catalog is not reached.
- A wolf can only be struck after a recent hit between the pair (decision 47), so each striker is staged as just hit by its victim.
- A compiled person holds 0 defence until its first recompute, which floors it at 1; the expected stats after healing take that floor.
- The scene was run only after the engine code was written; no red run on main was made.

Step 6a (the daily count):
- `body_fields` of the review record holds `wounds`, the sorted kinds, one entry per wound; `healed_ticks` is not written. No test pinned the field list.
- `nightly_batch_wounds.py` sums a record by day, fighters (a fight mark that day) apart from the others; `daily_report_wounds.py` shows it after "Is worn gear mended?".
- "Wounds at once, per wounded body" is a mean over wounded ticks: the record holds no wound ids. Guarding is the guard movement mode. Time in cover is left out: the record does not tell it from other repositioning. "Wounds per wounded body" and "time guarding or in cover" are also asked for the PR text (design-fit note 11).

Step 6b (the documents):
- Divergence 2.382 replaces DEV-005, which is marked REPLACED.
- `docs/compliance/checklist.md` is left as it is: it is historical and states no permanent wound. `docs/core/state.md` and `entities.md` only name the fields. `survival-needs.md` speaks of health healing, not wound records.
- Also brought into line: `registries/world_glossary.jsonl` (two entries said a wound does not heal) and one paragraph of `character_building_design.md`.
- The parity and event ledger validators were not run by hand (a read-only command was refused); the tests under `tests/tools` cover them in the queued check.

Repairs after review:
- `rest_factor` is the one number for "rest heals faster": `HealingTable.resting_ticks` is now the awake period divided by it (still 4800). ch01's wording is unchanged, its values hold.
- The damage tags are read when the blow lands, not when it begins; rpg-planner accepts this departure from designer ruling 3 (same result in play).
- COMB-105 (scar decay) is `unsupported`: no scar decays. COMB-073 cites the test that runs the healing code.
- The digest pin has a second fixture with a wound and a scar; the version stays v13.
- The two scar tests in `test_rpg_depth.py` run `heal_wounds`; the scene lost an assertion that could not fail.

Tests whose expectation changed (step 3):
- `test_rpg_depth.py`: the healed-wound test and the two apply tests for `scars_add` and `wounds_heal` are gone (no such fields); one test added for wounds and scars rounded once.
- `test_level_up_growth.py`: a wound in the list counts; there is no healed one to leave out.
- `test_event_extractor_vitals.py`: a healed wound is one that left the list. The dead-body case is in `test_wound_healed_needs_a_living_body.py`, outside the modules the pinned extractor corpus records.
- `test_checkpoint_group_fields.py` and `test_checkpoint_schema.py`: the list of fill rules and the map of record classes take the two wound rows.
- The digest scheme pins say v13.

Tests whose expectation changed:
- `test_tactical_wound_scar_wiring.py`: a scar no longer moves the cover line (ruling on the design-fit notes, note 1); the read is the summed severity, not the penalty aggregators.
- `test_rpg_depth.py`: wounds are made from a kind row and a share; a wound no longer slows.
- `test_direct_combat_outcomes.py`: attack and defence penalties are fractions, speed is 0, bare hands give bruise and deep wound.

## Test Summary
- On the finished code 653a7bf915, job q1688: units of core, combat, engine and content, the scene of changing gear, hazardous land: 6173 passed, 3 skipped; mypy clean on the changed source files of the last repairs.
- On the same head, job q1689: units of tools and observability, static tests, three healing scenes and the scene of this ticket: 4091 passed, 1 skipped.
- Before the repairs after review, jobs q1679 and q1683: units of observability and tools, the review record through the real kernel, the scene, static and architecture tests: 3837 and 660 passed.
- Scene: two kinds of body take wounds in the real kernel, heal, and keep a scar after a deep one; controls in the same file: a sleeping body needs half the time, a light blow leaves nothing.
- This PR's CI is the full round.

## Files Changed
- data/content/combat/wound_kinds.yaml
- docs/brainstorm/render-and-art/visual-system-planning.md
- docs/brainstorm/rpg_expected_schemas.html
- docs/brainstorm/rpg_feature_atlas.html
- docs/brainstorm/rpg_simulation_wiring_map.html
- docs/core/update_intents.md
- docs/engine/contracts/substrate_baseline_contract.md
- docs/engine/contracts/tactical_contract.md
- docs/engine/deterministic_execution.md
- docs/engine/known_limitations.md
- docs/event_ledger/entity.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/content_usage_matrix.md
- docs/mechanics/damage_formula_contract.md
- docs/observability/review_record.md
- docs/parity_ledger/combat_movement.yaml
- docs/plans/systemic_world/character_building_design.md
- docs/simulation_quality/event_type_coverage.md
- docs/world_rules/scenarios/life-body-batch-05.md
- registries/mechanisms.yaml
- registries/world_glossary.jsonl
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/schema.py
- src/content/settings_schema.py
- src/content/wound_kind_checks.py
- src/content/wound_kinds.py
- src/core/state.py
- src/core/update_models/combat.py
- src/engine/apply.py
- src/engine/checkpoint.py
- src/engine/checkpoint_fields.py
- src/engine/checkpoint_schema.py
- src/engine/combat.py
- src/engine/level_up_choice.py
- src/engine/natural_healing.py
- src/engine/patches.py
- src/engine/rpg_depth.py
- src/engine/tactical.py
- src/engine/wound_healing.py
- src/observability/extraction/vitals.py
- src/observability/review_record_rows.py
- src/perf/benchmark_record.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/integration/combat/test_wound_healing_permanence.py
- tests/integration/observability/test_kernel_event_recording.py
- tests/integration/optimization/test_apply_plan_parity.py
- tests/mechanic_scenarios/test_wounds_heal_in_kinds.py
- tests/unit/combat/test_direct_combat_outcomes.py
- tests/unit/combat/test_tactical_wound_scar_wiring.py
- tests/unit/combat/test_the_blow_picks_the_kind_of_wound.py
- tests/unit/content/test_wound_kinds.py
- tests/unit/core/test_rpg_depth.py
- tests/unit/engine/test_canonical_digest_equals_reference.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_checkpoint_old_wounds.py
- tests/unit/engine/test_checkpoint_schema.py
- tests/unit/engine/test_fight_record.py
- tests/unit/engine/test_hash_scheduler.py
- tests/unit/engine/test_proof_digest_contract.py
- tests/unit/engine/test_wound_healing.py
- tests/unit/observability/test_event_extractor_vitals.py
- tests/unit/observability/test_review_record.py
- tests/unit/observability/test_wound_healed_needs_a_living_body.py
- tests/unit/perf/test_benchmark_record.py
- tests/unit/perf/test_long_run_record.py
- tests/unit/perf/test_proof_digest_populated_parity.py
- tests/unit/progression/test_level_up_growth.py
- tests/unit/progression/test_level_up_rounding.py
- tests/unit/tools/test_daily_report_wounds.py
- tools/test_architecture/daily_report_explore.py
- tools/test_architecture/daily_report_mending.py
- tools/test_architecture/daily_report_power.py
- tools/test_architecture/daily_report_sections.py
- tools/test_architecture/daily_report_stand.py
- tools/test_architecture/daily_report_wounds.py
- tools/test_architecture/nightly_batch_activity.py
- tools/test_architecture/nightly_batch_mending.py
- tools/test_architecture/nightly_batch_record.py
- tools/test_architecture/nightly_batch_wounds.py
- tools/test_architecture/report_common.py

## Completion Summary
A blow that takes a quarter of full health or more leaves one wound: a bruise, a cut or a deep wound, by the blow's damage tags and its size. A wound weakens attack, defence and largest health until it has healed (about 1, 3 and 6 days awake, twice as fast asleep or resting); a deep one leaves a scar for good, at most five on a body. All numbers are in one data record. Ended wounds and scars are recorded as events, and the daily report counts wounded bodies by day and kind.
