---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261210-THE-LIFECYCLE-SCORE-RUN-HELPER-RESTORES-THE-OBSERVABILITY-MODE-IT-SETS
phase: done
date: 2026-12-10
tags: [determinism, observability]
---

# TCK-20261210-THE-LIFECYCLE-SCORE-RUN-HELPER-RESTORES-THE-OBSERVABILITY-MODE-IT-SETS

## Title
The lifecycle-score run helper restores the observability mode it sets, so a test that drives it no longer turns later tests' child processes from LIGHT to NORMAL

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Request Summary
Child of TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN. Its stage 1b bisect (S9 #1045 7580329147, result 7580407462) names the polluting site: `tools/entity_lifecycle_score.py:79`, in `_run_for_analysis()`, does `os.environ["SIM_OBS_MODE"] = obs_mode` and never restores it. `tools/simq_long_run_observation.observe_world(obs_mode="NORMAL")` reaches it, and so do three tests in `tests/tools/test_simq_long_run_observation.py` (test_observe_one_world_produces_both_signals, test_observe_world_cleans_up_its_own_run_dir, test_engine_driven_only_once_per_world). Each of them alone, followed by `test_unit_corpus_matches_pinned_fixture`, gives "140 pinned extract() outputs moved ... mode LIGHT -> NORMAL", because the characterization corpus starts child processes with `{**os.environ}`. An in-process env probe shows SIM_OBS_MODE going from None to NORMAL after the first of them and staying NORMAL. rpg-planner owns the tool (sim-artifact analysis is RPG observability) and wants the fix at the polluting site, reviewed as a diff before any edit.

## Scope
1. In `_run_for_analysis()`: save the previous SIM_OBS_MODE (absent counts too), set it to `obs_mode` for the run, and restore it in a `finally`. If it was absent, delete the key; never leave it as "" or "None". A small context manager inside the tool is fine.
2. Unit tests (tests/tools, next to the tool's existing tests):
   - os.environ is identical after the call, both when the variable was absent and when it was set to some value X;
   - the run still sees `obs_mode` during the call: patch the inner run step and read the env from inside it.
3. A report-only list, in the ticket, of other `os.environ[...] =` writes in run helpers under tools/ and src/, from a grep. Fix only the same pattern in the same file.

## Out of Scope
- Any change to the characterization tests, their pinned outputs, or the victim side (ordering or isolation workarounds).
- The agent_orchestration sys.path half of the parent ticket (agent-working-planner-u24's domain).
- Fixing other env writers found by the grep (each gets its own ticket if real).

## Acceptance Criteria
- [x] AC1: rpg-planner approves the diff before any edit; the approval id is cited here. (Met 2026-12-10: rpg-planner OK on patch sha256 3e08cd485592b2dc3b13fd942c01ae7c4f7c5461b2f62c67b3295e0b2528444b, #1045 7580519255, relayed by testing-planner.)
- [x] AC2: the unit tests in Scope 2 exist and pass, and each fails on the unfixed code (mutant read or executed, labelled). (Met 2026-12-10: 4 tests, test_entity_lifecycle_score.py 29 passed; the mutant is a READ, inspected, not executed: on the unfixed code the tests error at monkeypatch.setattr because `_run_kernel_for_analysis` does not exist, and a variant that keeps the helper but drops the restore fails the absent, set and raise tests on their os.environ asserts.)
- [x] AC3: the stage 1 pairs p3 and p4 (test_simq_long_run_observation.py, then the unit-corpus test or the kernel[lifecycle_full_coverage_world] test), red on caea7c340, run green on the fixed head under their own S9. (Met 2026-12-10: proof job 1 at 6e474f1b3, p3 pair 9 passed and p4 pair 9 passed, run_proof_short.sh 2d71cda8, rpg GO 16:53.)
- [x] AC4: the grep list from Scope 3 is recorded, report-only.

## Related Tickets
- TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN (parent)
- TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN (same class)
- TCK-20260808-LIFECYCLE-SCORE-MIDRUN-SPAWN-METADATA-GAP (earlier work on the same tool)

## Related Docs
- `docs/guides/entity_lifecycle_score.md` (states that the tool runs at SIM_OBS_MODE=NORMAL)
- `src/observability/config.py` (`ObservabilityConfig.get_mode`: override, then SIM_OBS_MODE / RPG_OBS_MODE, then LIGHT)

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/entity_lifecycle_score.py` (`_run_for_analysis`)
- `tools/simq_long_run_observation.py` (`observe_world`)
- `tests/tools/test_simq_long_run_observation.py`
- `tests/unit/observability/test_event_extractor_characterization.py` (the victim; unchanged)

## Assumptions / Open Questions
- The CLI behaviour stays the same: the run inside the call still sees `obs_mode`. Only the process env after the call changes.

## Durable state, lifecycle and clocks
N/A: no src change; process environment only.

## Problem
`tools/entity_lifecycle_score.py:79` sets `SIM_OBS_MODE` for the whole process and never restores it. Any later child process inherits NORMAL, so the extractor characterization tests fail whenever they run after a test that drives the tool (#1045 7580407462).

## Approach
Save, set and restore the variable around the run inside the helper, with unit tests for both the restore and the in-call value.

## Revert Path
Revert the one helper change and its tests. The order dependence comes back, and nothing else changes.

## Implementation Notes
2026-12-10 (testing-implementer): the fix is commit 96a4ee6ef on branch testing-order-dependence-bisect: a context manager `_observability_mode_env` in tools/entity_lifecycle_score.py saves SIM_OBS_MODE (absent counts too), sets it, and restores it in a `finally` (an absent variable is deleted again, never left as "" or "None"). `_run_for_analysis` keeps its name and signature and wraps `_run_kernel_for_analysis` (the old body, minus the one env write). Four unit tests in tests/tools/test_entity_lifecycle_score.py: absent before and after, a previous value put back, the run sees obs_mode during the call (the inner step is patched and reads the env), and the value is restored when the inner step raises. Mutant (inspected, not executed): on the unfixed code the new tests error with AttributeError because `_run_kernel_for_analysis` does not exist; a variant that keeps the helper but drops the restore fails the absent, set and raise tests on their os.environ asserts and passes the "sees obs_mode" test.

Scope 3, the grep list (report-only; `grep -rn "os.environ\[[^]]*\] *=" --include=*.py tools src`; the saved list has sha256 95b906d693fcf7d45569236c1801f0368fec83731e295f8212fa2a24d53cb752):
- tools/entity_lifecycle_score.py:76 and :83: the fixed helper itself.
- tools/perf/turbo_run.py:50-52 (LOKI_URL, DISABLE_KAFKA, REDIS_URL) and tools/perf/live_map_ws_payload_measure.py:192 (RPG_API_KEY_HASHES): perf tools, owned by perf-planner; perf-planner is to be told when it is back (testing-planner asked the lead to relay it); the grep does not show them to be run helpers called from tests (not checked further).
- src/: none.
- Other forms: os.environ.setdefault at tools/knowledge_search.py:38-39 and tools/search_mcp.py:24-25 (HF_HUB_OFFLINE, TRANSFORMERS_OFFLINE). rpg-planner's note: these are module-level process config, not the same pattern. No os.environ.update or os.putenv in tools/ or src/.

## Test Summary
test_entity_lifecycle_score.py 29 passed (4 new); the p3 and p4 pairs green on the fixed head; the 447-file order has 0 reds in the extractor characterization file. See the parent ticket's run record.

## Files Changed
- tools/entity_lifecycle_score.py
- tests/tools/test_entity_lifecycle_score.py

## Completion Summary
`_run_for_analysis` no longer leaves SIM_OBS_MODE set: the previous state (absent counts too) is restored in a `finally`. The extractor characterization tests, which started children that inherited NORMAL, pass again after any test that runs a world. Limits: the mutant check is a read, not executed; other `os.environ` writers found by the grep (tools/perf, module-level HF setdefaults) are report-only and unchanged.
