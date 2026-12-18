---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES
phase: open
date: 2026-12-19
tags: []
---

# Test plan (written at close, 2026-12-19, from the q100 kit output)

## New tests (24 passed in q100)
- tests/unit/core/test_food_taboos_table.py: matcher table, TABOO_NEEDS key equality with TABOO_MATCHERS, validate_taboos.
- tests/unit/engine/test_food_taboos_read_by_the_diet_check.py: generic diet-check read, empty species list may eat own kind, culture seam, plus the species-pair memo tests (memo equals the uncached answer for every ordered kind pair; a second read does not reach the catalogue; can_eat equals the uncached rule over gate-world pairs).
- tests/unit/engine/test_appraisal.py: a faction does not hunt its own members, rewritten into two tests.
- tests/unit/tools/test_mechanism_registry_completeness_check.py: scope pin 425 -> 426.

## Domains run in q100 (all @slow included, -m "not extra_slow")
unit/engine 2173 passed 1 failed; content 378; content_semantics 28; core 448; combat 183; observability 1398; mechanic_scenarios 244 (+2 xfailed, 1 xpassed); integration 1224 passed 1 failed; tests/tools wolf_starve 43; named modules 1963 passed 2 failed; slow list 100 collected, 0 without a result, all PASSED. mypy 0 new; import_contracts 17 kept 0 broken; code health OK.

## Reds, mapped by test id (none caused by R2)
1. tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py::test_v5_fires_for_an_alive_entity_that_acts_outside_the_world_extent: order-dependent, passed alone at both arms in q94.
2. tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py::test_a_kernel_on_a_mocked_rng_writes_no_run_folder_into_the_real_data_runs: order-dependent.
3-4. tests/unit/worldassembly/test_corpus_diversity.py::test_simq_routing_test_seed42_{500t,1000t}_cognition_grade_stability: failed at base in q94.
5. tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry: failed at base in q94; closes with the registry regeneration.
Not red now: test_wider_scope_numbers_pinned (passes at 426).

## Gate-world checks
Trajectory and t0 hashes equal; tick ratio 1.012/1.024/0.968; STOP lines none new; faction resolution and is_wild_creature agreement as in investigation.md.
