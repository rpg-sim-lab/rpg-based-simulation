---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD
artifact_type: test_plan
---
# Test plan: caravan waystation
Written at close on 2026-12-06 from the records cited here, not alongside the work. The numbers live in the cited records; none are copied here.

| id | check | record | AC |
|---|---|---|---|
| T1 | frozen compile-only check, 35 cells | /home/vboxuser/hc-caravan/check_result.txt (read_cells.py, check_cells.py, before.json, after.json) | AC1 (no gate-cell escort off its own region), AC2 (only the caravan bodies' start region changes) |
| T2 | gate re-run: the 11 corpus grade tests that read a 7-world anchor, 6 before arms measured and 5 reused from the sealed r5 pass, plus the population test (floors only) | GO #1045 7452941874; seal /data/vboxuser/gate-rerun/out/SHA256SUMS (sha256 caafc350); the per-test table is the moved-baselines draft (sha256 cfffc188) | AC3 (moved baselines listed with measured numbers; no re-anchor) |
| T3 | the coverage test | tests/integration/content/test_resource_region_coverage_corpus.py::test_no_entity_of_any_role_spawns_in_an_unresolved_region_corpus_wide, after the allowlist line | the new region has a disposition |
| T4 | the known-red report test | tests/unit/tools/test_slow_regression_report.py, with the pin at the HERO entry | the known-red edits and the pin agree |
| T5 | freshness and registry tests | tests/integration/worldassembly (compile reports) and tests/tools/test_corpus_registry.py, after the generated files were regenerated | generated files are current |
| T6 | the pre-push set | run by the implementer before the push; counts are reported to rpg-planner-ubuntu, not stored here | no new red |

Not tested: seeds outside 42-46, and the 16 anchored keys no corpus test reads (the first scheduled slow run on main after the merge reports them).
