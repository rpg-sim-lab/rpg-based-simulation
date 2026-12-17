---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261217-RETRO-MAIN-TEST-LOADS-REAL-TOOLS-CORPUS
phase: done
date: 2026-12-17
tags: [agent-monitoring, retro]
---

# TCK-20261217-RETRO-MAIN-TEST-LOADS-REAL-TOOLS-CORPUS

## Title
test_generate_retro's end-to-end main() test reads the real tools corpus and runs out of memory

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 1; src 0; layers 0

## Request Summary
Finding from rpg-planner (2026-12-17). Filed by agent-working-planner-u24.

`tests/tools/test_generate_retro.py::test_main_regenerating_over_hand_authored_report_preserves_notes_end_to_end` ran out of memory twice on the u24 measure host:
- q67 (12-16, main bf4cce4c4): an xdist worker (`-n 2`) died with MemoryError in execnet serialise at this test.
- q69 (12-17, a head based on fdc2e0de3): `-p no:xdist` under a systemd `MemoryMax=6G` scope died with OSError(12) / "lost sys.stderr" right after `test_default_path_constants_are_absolute_under_repo_root`. Log: `/mnt/data2/rpg-measure/held-move/kit_v2/trees_rest_tools_1.out`.

This breaks the tests/tools step of every RPG kit; those kits now deselect the test and run it on its own.

Cause (inspected on origin/main 2026-12-17, not traced at runtime): the test patches `RUNS_FILE`, `EVENTS_FILE` and `RETRO_DIR` (the autouse fixture patches `DEFAULT_DB_PATH`), but not `DEFAULT_TOOLS_FILE`, which is the real `agent-working/agent-monitoring/data` directory. So `main()`:
- builds the tmp index from the real tools shards, because `_load_runs_and_events` passes `tools_file=DEFAULT_TOOLS_FILE` to `build_index.build`;
- loads every tools row again (`all_tools = _load_source(DEFAULT_TOOLS_FILE, "tools")`);
- loads the session-layer families from the same real directory (`_session_layer_section`; the other `data_dir = DEFAULT_TOOLS_FILE...` readers do the same).

The u24 main checkout has 294 tools shards, 134 MB of JSONL (W46 alone has 407 files). That becomes several GB as Python dicts.

CI sees the same cost but no failure. On main run 49838058164 (fdc2e0de3), job "Tools · f–z" passed. This test took 9.59 s, the 2nd-slowest in that job (junit). The runner's memory use was not measured. The test grows with every week of real data, so CI is exposed too.

## Scope
1. Make the test hermetic: point `DEFAULT_TOOLS_FILE` at a tmp file or directory, and do the same for any other real-data path that `main()` reaches (gate ledger, `_ledger_blocks`, session-layer families). Then `main()` reads nothing outside `tmp_path`.
2. Check every other test in `tests/tools/test_generate_retro.py` that calls `main()` or `_load_runs_and_events()` for the same leak. Fix those the same way.
3. Add a guard: a test that fails if `main()` opens a path outside `tmp_path` under `agent-working/agent-monitoring/data`. For example, monkeypatch `_load_source` or `open` and record the paths it sees. Alternatively, move the isolation of `DEFAULT_TOOLS_FILE` into the autouse fixture, next to `DEFAULT_DB_PATH`.

## Out of Scope
- Closing W46-W50 shards (`make agent-monitoring-close-week`), which is separate housekeeping.
- Changing `generate_retro.py` itself, unless the fix needs a seam. If it does, keep it minimal and say so.
- `test_zero_invocation_flag_current_domain_skills_all_excluded_on_real_corpus`: it reads the real corpus on purpose. Note its runtime in the Completion Summary, nothing more.

## Acceptance Criteria
1. The test passes and reads no file under the real `agent-working/agent-monitoring/data` (shown by the guard in Scope 3).
2. Its CI junit time on the PR head is under 1 s (was 9.59 s).
3. CI green on the PR, tools a–e and f–z. No local run of tests/tools on u24 without rpg-planner's host slot. Local runs are limited to `tests/tools/test_generate_retro.py`, with the slot.
4. The Completion Summary lists every test that leaked the real corpus, before and after.
5. rpg-planner is told when it lands, so the kits can stop deselecting it.

## Related Tickets
TCK-20260915-RETRO-CLI-OVERWRITES-HAND-AUTHORED-NOTES (added the test), TCK-20260713-MONITORING-RETRO-INDEX-MIGRATE (the index path and the autouse fixture), TCK-20261001-RETRO-REPORT-READ-ONLY. overlap scan (search_docs 2026-12-17): none duplicate.

## Related Docs
docs/guides/agent_monitoring.md (Retrospective Process).

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_generate_retro.py; tools/agent-monitoring/generate_retro.py (`main`, `_load_runs_and_events`, `_session_layer_section`, lines 2253/2293/2321/2341 readers).

## Assumptions / Open Questions
- The memory peak may come from the index build, from `_load_source`, or from both. Either way, isolating `DEFAULT_TOOLS_FILE` removes both.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
A unit test reads the whole real agent-monitoring tools corpus (134 MB) and runs out of memory on 6 GB limits.

## Approach
Patch `DEFAULT_TOOLS_FILE` (and the other real-data paths `main()` reaches) to `tmp_path`, ideally in the autouse fixture, and add a guard test.

## Revert Path
Revert the one commit.

## Implementation Notes
- `hermetic_data` fixture: an empty tmp tree behind `RUNS_FILE`, `EVENTS_FILE` and `DEFAULT_TOOLS_FILE`.
- Autouse guard wraps `main()`: it fails before reading anything if one of those three still points at the real tree. It is not an autouse redirect, because six other tests in this file read the real corpus through `DEFAULT_TOOLS_FILE` on purpose, and one asserts the constant sits under the repo root.
- `test_main_opens_nothing_under_the_real_monitoring_data` records every open during a `--week` run, gate ledger reader included.
- Tests that could read the real corpus before: `test_generate_retro_days_flag_does_not_raise_on_legacy_start_ts` and `test_main_regenerating_over_hand_authored_report_preserves_notes_end_to_end` (tools shards, index and load); `test_main_dedupes_before_computing_run_summary` (session-layer and gate ledger files only); `test_no_sys_exit_1_on_missing_index_in_generate_retro` and `test_load_runs_and_events_finds_real_data_from_a_foreign_cwd` (tools shards, index build); `test_generate_retro_produces_clear_error_message_if_build_on_demand_disabled_or_fails` (file mtimes only). After: none reads the tools shards; the foreign-cwd test still reads real runs and events, which is its purpose.
- Not changed, out of scope: the tests that call `_load_source` on the real corpus directly (correlation, parity read-path count, skill-usage counts, backend-testing, domain skills, api-design). A local run of the whole file still loads the tools corpus in each of them.
- `generate_retro.py` is unchanged.

## Test Summary
CI run 49871131841 (PR #1149, head cc1987cd8), tools f-z junit: `test_main_regenerating_over_hand_authored_report_preserves_notes_end_to_end` 0.153 s (was 9.59 s), `test_main_opens_nothing_under_the_real_monitoring_data` 0.304 s, foreign-cwd test 0.392 s, all passed. The job's one failure was the stale `docs/REGISTRY.yaml` (this ticket's file not registered), regenerated in the closing commit. Nothing was run locally.

## Files Changed
- tests/tools/test_generate_retro.py

## Completion Summary
The tests that call `main()` or build the index no longer read the real tools corpus (list and limits in Implementation Notes). `test_zero_invocation_flag_current_domain_skills_all_excluded_on_real_corpus` took 1.266 s on CI (noted only). To do after merge: tell rpg-planner, so the kits stop deselecting the test (AC5).

Follow-up finding for the planner to file: six tests in the same file still load the whole real tools corpus directly: `test_correlation_real_corpus_produces_a_real_number`, `test_parity_index_readpath_call_count_matches_real_corpus_state`, `test_skill_usage_section_matches_real_corpus_counts`, `test_backend_testing_post_fix_state_not_currently_flagged`, `test_zero_invocation_flag_current_domain_skills_all_excluded_on_real_corpus`, `test_real_corpus_api_design_and_performance_covered_not_flagged`.
