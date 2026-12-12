---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan: TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY

## Proof Plan
- level: unit (CLI `main()` over the real aggregates, scratch ledger)
- proof kind: regression plus read-back of the written row
- oracle source: ticket AC1-AC3
- expected effect: each of the five exits 0 with WARN; a blocking condition still exits 1
- selected commands: the list under "Run"

## New tests
1. Parametrized over the five: that `check_*` returns FAIL, the rest PASS; exit 0, line says WARN with its evidence, row read back has `sub_results` WARN, verdict FAIL, blocking false (AC1, AC3).
2. frontmatter_valid FAIL beside a report-only FAIL: exit 1, row blocking, both values recorded (AC2).
3. Aggregate called directly with a WARN writes one `report_only` row; with none, writes nothing; `main()` writes no extra row (D4).
4. `validate_record` accepts `WARN` and still rejects `MAYBE`.
5. `gate_ledger list` shows `report_only=`; `--unresolved` omits the report-only row.
6. done-checker.md states the WARN transcription rule.

## Existing tests that change (planner decides)
| Test id | Old | New |
|---|---|---|
| tests/tools/test_done_checker_static.py::test_run_static_precheck_surfaces_fail_not_masked | working_log_no_row_yet FAIL | WARN |
| same file::test_run_finalize_selfcheck_surfaces_incomplete_stored_artifacts | migration_complete FAIL | WARN |
| same file::test_run_finalize_selfcheck_zero_rows_fails (rename ..._warns) | working_log_exactly_one_row FAIL | WARN |
| same file::test_run_finalize_selfcheck_duplicate_rows_fails (rename ..._warns) | working_log_exactly_one_row FAIL | WARN |
| same file::test_run_static_precheck_wires_reverse_check_blocking (rename ..._reports) | docs_to_update_coverage FAIL | WARN |
| tests/tools/test_post_native_run_check.py::test_done_ticket_without_working_log_row_fails_naming_the_check | a missing row fails the backstop | it does not. The assert may stay green only because the untracked fixture also fails registry_entry_regenerated, so rename to that failure and assert the check line by name |

Stay green, by reading (not run yet): the `check_*` unit tests (functions unchanged), test_route_fields_and_consistency, test_gate_verdicts 117-138 (stubs the aggregates), the reason-class tests, `test_cli_prints_readable_output_and_exits_nonzero_on_known_failure` (ticket_finalized still blocks), both `classify_checklist_failure` tests. No condition count changes (8 precheck, 4 finalize).

## Run (rpg-planner host slot first)
tests/tools for done_checker_static, done_checker_audit, done_checker_ticket_lookup, gate_ledger, gate_verdicts, post_close_check, post_native_run_check, route_fields_and_consistency; every `git grep -l` hit in tests/ for the changed modules; ruff; mypy.
