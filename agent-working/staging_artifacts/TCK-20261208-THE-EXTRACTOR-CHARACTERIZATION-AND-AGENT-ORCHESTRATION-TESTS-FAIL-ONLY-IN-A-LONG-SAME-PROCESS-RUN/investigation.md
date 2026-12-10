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
