---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN
artifact_type: investigation
tags: [testing, determinism]
---

# Investigation (static reading only, 2026-12-10; nothing has run; every line is inspected, not executed)

Source of the failures: the 447-file `-n 1` run at head 029c93423 (/mnt/data2/rpg-measure/route-test-scope-selector/tests_029c93423.out, list test_list_029c93423.txt). No cause is claimed here: the cause is named only by a bisect that names the polluting test or file.

## agent_orchestration (ModuleNotFoundError)
- `tests/agent_orchestration/test_validator_no_network_calls.py:22` imports `agent_orchestration.errors`. The package is `tools/agent_orchestration/`, so the import works only when `tools/` is on sys.path. `pyproject.toml:135` sets `pythonpath = ["."]` only, and there is no `tests/agent_orchestration/conftest.py`.
- The only sys.path insert for `tools/` in that directory is at import time of `tests/agent_orchestration/test_bootstrap_vocabulary_equality.py:30-31`.
- The 447-file list holds only `test_validator_no_network_calls.py` from that directory (line 6) and not the bootstrap file. The alone-run on 12-08 ran the whole directory (59 passed), where the bootstrap file is collected first.
- So the reading is: selection dependence, not order dependence. Prediction to test: that one file alone fails with the same ModuleNotFoundError.

## Extractor characterization (mode LIGHT -> NORMAL)
- `corpus.run_corpus` and `run_kernel_scenario` (tests/unit/observability/extractor_characterization/corpus.py:39, 51) start child processes with `env = {**os.environ, ...}`. A child resolves its mode from `ObservabilityConfig.get_mode()` (src/observability/config.py:289): override, then `SIM_OBS_MODE` / `RPG_OBS_MODE`, then LIGHT.
- So any earlier test in the same process that leaves `SIM_OBS_MODE=NORMAL` in `os.environ` would move every pinned row from LIGHT to NORMAL in the children. That fits the failure text ("mode LIGHT -> NORMAL", 1400 rows moved in the kernel scenarios).
- Writers of those variables (grep over src, tools, tests): `tools/entity_lifecycle_score.py:79` does `os.environ["SIM_OBS_MODE"] = obs_mode` with no restore. Its caller chain is reached by `tests/tools/test_simq_long_run_observation.py` (position 259 of the 447 list; `test_observe_one_world_produces_both_signals` runs a real world through it). Other writers only build env copies for subprocesses (tests/architecture/test_phase19_..., tests/api/*) or are rpg_measure tools, and `tests/unit/observability/test_decision_trace.py` clears its overrides in an autouse fixture.
- This is a candidate to test (stage 1, p3 and p4), not a finding. If `os.environ` is not what differs, the bisect (stage 2) decides.
- Also open: S2a re-recorded the extractor fixture for lifecycle_full_coverage_world (owner U6) after 12-08, so part of the 447-order failure may be gone or changed on current main; the probes run on current main.
- The 140 moved unit-corpus rows name test_event_extractor_identity.py, which is not in the 447 list. The unit corpus is recorded by a child pytest over every `test_event_extractor_*.py` file (corpus.py:36), so that file set is fixed by the glob, not by the parent's selection.

## 2026-12-10: stage 1 and stage 1b evidence (executed; facts and the ids, no conclusion beyond them)
Head caea7c340 on main 771d0c525; interpreter /mnt/data/Working/rpg-based-simulation/.venv/bin/python -B -m pytest -n 1; outputs in /mnt/data2/rpg-measure/order-dependence-bisect/ (outside the repo).

**Stage 1** (S9 #1045 7580116693 item b, script run_stage1_probe.sh e02a66d1 (v1 d8b34b9e had a `-k` that deselected the polluter), rpg GO 15:37; out stage1_caea7c340/; posted #1045 7580279821):
| probe | what ran | result |
|---|---|---|
| p1 | tests/agent_orchestration/test_validator_no_network_calls.py alone | 1 error, ModuleNotFoundError: No module named 'agent_orchestration' |
| p2 | tests/agent_orchestration (whole dir) | 59 passed |
| p3 | tests/tools/test_simq_long_run_observation.py, then test_unit_corpus_matches_pinned_fixture | 1 failed, 8 passed; 140 pinned outputs moved, mode LIGHT -> NORMAL |
| p4 | the same file, then test_kernel_scenario_matches_pinned_fixture[lifecycle_full_coverage_world] | 1 failed, 8 passed; 1400 pinned outputs moved, mode LIGHT -> NORMAL |
| p5 | test_unit_corpus_matches_pinned_fixture alone | 1 passed |
Stage 1 data/runs ids (3, cleaned under S12 #1045 7580289519): run_1796891986_5169_1737424_1a4ad64d, run_1796892002_5169_1738553_f38e913e, run_1796892027_5169_1739482_d3f45f80.

**Stage 1b** (S9 #1045 7580329147, script run_stage1b_name.sh f25a0f86 (v1 1add3ef6 used a teardown hook that can run before monkeypatch's undo), rpg GO 15:43; out stage1b_caea7c340/; analysis posted #1045 7580407462):
- Each of the 8 tests of the file singly, then the corpus test, own process: b2 test_observe_one_world_produces_both_signals, b3 test_observe_world_cleans_up_its_own_run_dir and b5 test_engine_driven_only_once_per_world fail ("1 failed, 1 passed"); b1, b4, b6, b7 and b8 pass ("2 passed").
- m1, one in-process run of the file at -n 0 with a pytest_runtest_logreport hook (teardown reports): SIM_OBS_MODE None before the run and after the first test, NORMAL after the second test and until the end; RPG_OBS_MODE None throughout.
- Site named by testing-planner (#1045 7580407462): tools/entity_lifecycle_score.py:79, `os.environ["SIM_OBS_MODE"] = obs_mode` in `_run_for_analysis`, reached through tools/simq_long_run_observation.py:78 `observe_world`; the three failing tests are those that call `observe_world`.
Stage 1b data/runs ids (8, S12 pending the lead's record): the list is stage1b_caea7c340/data_runs_ids_new.txt (run_1796892216_5169_1748900_70a1567d to run_1796892332_5169_1754238_9c981561).
Not yet established: the agent_orchestration case is explained by p1/p2 plus the static reading (selection dependence); the fix for each is not drafted (owners: rpg-planner for the tool, agent-working-planner-u24 for tools/agent_orchestration, via testing-planner).
