---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS
artifact_type: test_plan
tags: [ai, agent-monitoring, observability]
---

# Test Plan — TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS

Scoped to `tests/tools/` (new and extended files below). Nothing runs against the real data root: each test uses `tmp_path`; gh is faked through the injected `run_command`. No heavy run; no `src/` test.

## Regression surface
- The hand closure tool's existing behaviour: run and event rows, working_log row, duplicate-row exit 1, `--review-ref`, `--path-reason`. The new hook must not change any of it.
- `record_run.py` for non-DONE and non-implement-ticket rows (no L1 write).
- `week_close.py`: the fold of every kind, the refusal of an unfinished week, idempotence on a second close.
- `post_close_check.py`: every other condition line; exit code 0.
- `tests/tools/test_agent_working_paths_guard.py` (new code uses `AGENT_MONITORING` constants, no literal `agent-working/...` joins) and the CI-workflow coverage test.

## Acceptance map
| AC | Test |
|---|---|
| 1. exactly one record, second write refused | `test_write_for_close_creates_one_file_and_refuses_the_second`; `test_second_close_of_the_same_ticket_in_another_week_is_exists_no_file_exit_unchanged` (a record already under week A, a close dated week B: `exists`, no file in B, hand tool exit code unchanged); `test_create_only_race_in_one_week_is_exists`; `test_closure_tool_writes_one_record_and_a_rerun_exits_as_before` (second call: `exists`, note printed, same exit code as without the hook) |
| 2. L2 byte-identical, pre-ticket close tolerated | `test_build_twice_is_byte_identical`; `test_close_without_l1_is_listed_with_no_l1`; `test_offline_fixture_run_needs_no_gh`; a test with a different dict order in the fixture gives the same bytes |
| 3. week close appends L3 | `test_week_close_appends_integration_rows_for_a_temp_week`; idempotent second close; unmerged PR skipped then appended by a later close; `--no-integration` |
| 4. E5 recorded | Not a merge test. `test_e5_takes_first_n_by_close_ts_and_names_each_missing_link` on a fixture; the real run is the follow-up |
| 5. condition 6 reports, report-only | `test_condition_6_recorded_missing_unknown`; the report exit code stays 0 with a missing record |

## Conditions (a) to (e) as tests
- (a) `test_hook_failure_warns_and_close_continues` (monkeypatch `write_for_close` internals to raise OSError, ValueError, a read-only directory, a full disk; the closure tool exit code and its other writes are unchanged); same for `record_run.py`.
- Hook placement (planner review P2): `test_hand_close_writes_exactly_one_record_with_writer_hand_and_no_exists_warning`; `test_record_run_main_with_pipeline_done_row_writes_one_record_with_writer_pipeline`; `test_record_run_main_with_a_hand_execution_mode_or_non_done_row_writes_none`; `test_record_run_helpers_imported_by_the_hand_tool_do_not_write_a_record` (calling `validate_record` and `compute_duration_s` writes nothing).
- Week-dir walkers (planner review P3): `test_week_close_leaves_closure_integration_jsonl_alone` (a temp week with a `closure_integration.jsonl` beside the shards: fold results and the second-close idempotence are unchanged, the file is not deleted or merged); `test_consolidation_and_retro_readers_ignore_the_integration_file`.
- (b) `test_post_close_check_exit_code_is_zero_with_missing_record`; a test that no workflow file is in the diff is part of the PR review, not a unit test.
- (c) The tests are scoped and fast; the plan names them, `-p no:cacheprovider`, no `-n`.
- (d), (e) Verified in review by `git diff --name-only origin/main`: no `src/`, `docs/mechanics`, `docs/engine`, parity ledger, CLAUDE.md, or open M1 branch file.

## Edge cases and failure modes
- `closure_record`: ticket id with unexpected characters (refused, nothing written); week boundary at `close_ts` (23:59:59 vs 00:00:00 UTC ISO week); `git merge-base` unavailable or timing out (`base_sha` null, still written); no session id in the environment (closer absent, claimed rows still listed, roles `unresolved`); a malformed `--approval-ref` (hand tool refuses before writing anything); a tmp file left by a crash (never read as a record: only `*.json` counts); an unparseable or unknown-schema file (skipped and counted by the reader, never a crash).
- `closure_view`: PR number read from a squash subject; a subject with no `(#N)` (`no_pr`); two closes in one PR (two rows, one `gh` call each distinct PR); `gh` returning non-JSON, an empty list, a nonzero exit (`gh_unavailable`, never "no checks" read as success); check-runs with several pages; a failing check; deterministic output when input order changes; no token or auth header in any row.
- `closure_integration`: a closure merged in a later week; an existing row (no duplicate); a row-order guarantee; `gh` offline (warning, no rows, fold untouched).
- `post_close_check`: a PR that moves three tickets and has one record; a record file that is not JSON.

## Test files
New: `tests/tools/test_closure_record.py`, `test_closure_view.py`, `test_closure_integration.py`, fixtures under `tests/tools/fixtures/closure_view/`.
Extended: the existing tests of the hand closure tool, `record_run.py`, `week_close.py` and `post_close_check.py` (file names confirmed at code stage).
Before any push (code stage): `tests/tools/test_agent_working_paths_guard.py`, `tests/tools/test_ci_workflow_test_coverage.py`, `tests/integrity/test_no_duplicate_content_blocks.py`, `tests/tools/test_generate_registry.py`, and `python3 -m tools.delivery.ci_lanes --run` (tools lanes only).
