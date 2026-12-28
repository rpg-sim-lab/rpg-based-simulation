---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-KINDS-MIND-COMES-FROM-ITS-SPECIES-DATA
artifact_type: test_plan
tags: [cognition]
date: 2026-12-27
---

# Test plan

Nothing here has been run. If a setup check fails, fix the staging, never the rule.

## Scene file
`tests/mechanic_scenarios/test_a_kinds_mind_moves_its_magic.py`, on `run_with_control`, seed 42, flags `{"no_frame_pacing": True, "no_replay": True}`, 40 ticks. Model: `test_a_skill_blow_takes_armour_through_the_real_tick.py`. This is the one effect in play that a kernel scene can show today; the limits are not connected (plan, Unresolved 1).
- **Bodies:** an elf (10) and an undead (4), built with `species_builder`, equal health and attack, each knowing `fireball`. One goblin target per arm, with enough health that no blow wounds it.
- **Control:** `stage_control` sets the caster's intelligence, wisdom and perception back to 5 with `dataclasses.replace`; `stage_treatment` returns the state as it is. Not `control_rule_off`: `run_with_control` builds both arms' bodies outside that context, so a patched helper would change nothing.
- **Setup check:** `judge_power(...).can_overcome` holds, the caster has stamina 25, and the target is within the skill's range.
- **Assert:** at least one fireball lands in each arm. Damage before armour differs from the control by int(attack + 18) against int(attack + 9) for the elf, and int(attack + 7.2) against int(attack + 9) for the undead. Plain blows are equal in both arms.

## Unit rows
| File | Rows |
|---|---|
| new `tests/unit/content/test_species_mind.py` | Every shipped species has the values of the plan's table. A missing word, an unknown word and a missing table each raise `SpeciesMindError` naming species and attribute. A table value of 1 or 11 is refused. A kind with no species row gives None. Changing a value changes the catalogue fingerprint. |
| new `tests/unit/world/test_every_build_path_gives_a_body_its_mind.py` | Compile, spawn, spawn with no archetype, birth, risen and generator spawn each give the species' values. A survivor keeps its carried intelligence. `world_boss` keeps 5. Source scan: every non-allowlisted `V2EntityBuilder(` file under `src` calls the helper; `compiler.py` counts through `with_declared_content`. |
| `tests/unit/strategic/test_cognition_capacity.py` | `derive_profile` for bodies built as wolf, slime and elf gives the table's places, leads, concerns and detours; no people kind is below two places when rested. |
| `tests/unit/content/test_layered_catalog.py` | Fixtures at :120 and :194 get the words and the table; their asserts stay. |
| checkpoint row, beside the existing restore tests | A state saved with 5, 5, 5 for an elf restores as 5, 5, 5. |

## Existing tests to run
```
pytest -q tests/unit/content tests/unit/entities tests/unit/worldassembly tests/unit/worldbuilding tests/unit/world tests/unit/core tests/unit/strategic tests/unit/progression tests/unit/combat tests/unit/domains tests/unit/cognition tests/unit/engine tests/unit/kernel tests/unit/replay tests/unit/observability tests/unit/ai tests/unit/tactical tests/unit/quest
pytest -q tests/architecture tests/unit/tools tests/api/test_metadata_api.py tests/tools/test_mechanic_scenarios_use_the_shared_runner.py
pytest -q tests/integration/content tests/integration/entities tests/integration/worldassembly tests/integration/world tests/integration/scenarios tests/integration/domains tests/integration/kernel tests/integration/pipeline
pytest -q tests/mechanic_scenarios
pytest -q tests/simulation_quality/test_species_intelligence_tier_corpus.py tests/simulation_quality/test_anchors_audit_mode.py
```
All of `tests/mechanic_scenarios` because scenes built on compiled worlds start from a changed state. Behaviour change: also the `@slow` tests of these domains, listed in the pull request. Also `mypy`, the import linter and `python3 -m codebase.health check`.

## Pins and recorded values
| Pin | Expected |
|---|---|
| `tests/simulation_quality/fixtures/grade_anchors.json` | may move; re-measure a sample first |
| `tests/perf/baselines/simq_corpus_*.json` | timing records; not re-recorded for this |
| `data/worlds/*/resolved/provenance_manifest.json` | 24 files hold a catalogue fingerprint, which changes. A search found no test that names the field, so leave them (inferred) |
| `tests/unit/kernel/golden/live_signals_v1.json` | stays: built from `src/perf/scenarios.py`, a fixture path not touched (inferred) |
| `docs/mechanics/content_usage_matrix.md` | one new row |
| Tuning literal baseline, arbiter hashes | must pass unedited: the numbers are in data |

A pin that moves outside this list is a finding for rpg-planner, not a re-record.
