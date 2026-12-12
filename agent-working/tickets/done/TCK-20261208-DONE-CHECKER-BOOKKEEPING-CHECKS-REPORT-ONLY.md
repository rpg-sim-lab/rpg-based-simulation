---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY
phase: done
date: 2026-12-08
tags: [delivery, process-improvement]
---

# TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY

## Title
Five bookkeeping close checks report instead of blocking, and their outcomes still go to the gate ledger

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 8; src 0; layers 0

## Request Summary
Owner answer Q3, #1045 7506452892 (ask 7506417623): "Yes (Recommended)". Five bookkeeping close checks go report-only instead of blocking:
- the working-log row checks;
- docs-to-update coverage;
- staging_artifacts_complete;
- migration_complete.

The change is made to the gate semantics, not by editing artifacts, and outcomes still go to gate_ledger. Evidence, history report Q3 (sha 1c49e7ca…0840, #1045 7506338152): all 355 FAIL rows in the gate ledger are bookkeeping sub-checks, none concerns code behaviour, and 23 were adjudicated `false_block`. Filed by agent-working-planner-u24 on 2026-12-08.

## Scope
1. In `tools/gate_checks/done_checker_static.py`, these conditions report instead of fail:
   - `working_log_no_row_yet` (static precheck, l.1048 on main a1b596a52);
   - `working_log_exactly_one_row` (Finalize self-check, l.1541);
   - `docs_to_update_coverage` (l.1051);
   - `staging_artifacts_complete` (l.1045);
   - `migration_complete` (l.1539).

   Each still runs and prints its result. A would-be FAIL becomes `WARN` (reported, not failed), using the advisory vocabulary the file already uses for its advisory adapters (l.509-543). The CLI exit code no longer counts them.
2. **Gate ledger.** Each of the five still writes its verdict row with the real result: a would-be FAIL is recorded as a report-only finding, distinguishable from a pass. That keeps `gate_ledger.py list` and retros able to count them. Recording stays bookkeeping, as CLAUDE.md states.
3. **Every consumer of these conditions keeps working.** Find them by search before changing anything:
   - implement-ticket.js Verify/Finalize;
   - `done_checker_audit.py`;
   - `post_close_check.py` (§28 conditions);
   - the done-checker agent card's condition count;
   - monitoring readers.

   Each one either reads the new report-only state or is listed as unchanged with the reason.
4. **The conditions that stay blocking are untouched:** frontmatter_valid, ticket_field_values_valid, ticket_location, registry_entry_regenerated, and every non-bookkeeping condition.

## Out of Scope
- Changing what any of the five checks detects.
- Any other condition.
- CLAUDE.md "After Work" and "Definition of Done" text, and delivery_process.md text. Each is its own owner ask with exact text, via lead-planner-u24, after this lands.
- Route-dependent staging artifacts (TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY).

## Acceptance Criteria
1. A ticket that fails any one of the five checks now closes. The check's line reads WARN with its evidence, and the exit code is 0 when nothing else fails. There is one test per check.
2. A ticket failing a still-blocking condition (e.g. frontmatter_valid) still exits non-zero. A test shows this.
3. Gate-ledger rows for the five carry the real result: a would-be FAIL is not recorded as PASS. A test reads the row back.
4. The consumer list from Scope 3 is in the ticket with each one's disposition. Tests for the consumers that read condition results pass.
5. Run before the S10:
   - tests/tools for done_checker_static, done_checker_audit, gate_ledger and post_close_check;
   - every `git grep -l` hit in tests/ for the changed modules;
   - ruff;
   - mypy.

   Any test pinning a condition's FAIL status, or a condition count, is a test-expectation change. List it and send it to the owner via the lead before changing it.

## Related Tickets
- TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY (same owner answers)
- TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY (later makes staging artifacts route-dependent)
- TCK-20260914-DONE-CHECKER-UNREACHABLE-FROM-HAND-ORCHESTRATED-CLOSURE (the working-log double-write guard in the closure tool stays)

## Related Docs
- docs/guides/delivery_process.md ("Recording what you did about a gate verdict")
- .claude/agents/done-checker.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY/ (plan.md, test_plan.md; route R2, no investigation.md)

## Related Code Areas
- tools/gate_checks/done_checker_static.py
- tools/agent-monitoring/gate_ledger.py
- tools/gate_checks/done_checker_audit.py, tools/gate_checks/post_close_check.py
- .claude/workflows/implement-ticket.js (read only, to find consumers; edits are an owner ask)

## Assumptions / Open Questions
- `record_hand_orchestrated_closure.py` refuses a second working-log row on its own. That guard is not one of the five and stays.
- The line numbers above are from before #1094 changed the file: find each condition by name.
- Owner #1093 7647520657 puts this in the delivery-route epic. Under the 12-10 rules the planner decides a test-expectation change in AC5 and notes it in the ticket and PR.
- If a consumer must change in implement-ticket.js to keep working, that edit comes back as an owner ask with exact text before it is made.

## Durable state, lifecycle and clocks
N/A: close tooling only.

## Problem
Five close checks block tickets on bookkeeping that history shows never caught a real defect (0 of 355 FAIL rows; 23 false blocks), and each block costs a fix-and-rerun round.

## Approach
Change the five conditions' status from FAIL to a reported WARN in done_checker_static, keep their gate-ledger rows truthful, and adjust each consumer.

## Revert Path
Revert the PR; the five conditions block again.

## Implementation Notes
Planner rulings on plan 304840b37 (R1-R6):
- The downgrade is in the two aggregates only; `check_*` functions and their direct callers are unchanged.
- Each aggregate writes its own `*:done_checker_static.report_only` row, so the pipeline keeps the real result with no implement-ticket.js edit. The done-checker card writes `PASS` with `WARN (report-only): ...`.
- `WARN` is now a valid ledger sub-result. Before, a precheck whose `data_runs_clean` said `WARN` had its whole row rejected and dropped.
- `post_native_run_check.py` no longer fails a native run for a missing working_log row or unmigrated artifacts (AC1), and now prints the checker's WARN lines.
- Test-expectation changes (planner, AC5): five `FAIL` to `WARN` in `tests/tools/test_done_checker_static.py`; the working-log backstop test in `tests/tools/test_post_native_run_check.py` became two tests.

### Consumers (Scope 3)

| Consumer | Disposition |
|---|---|
| `done_checker_static.main` (CLI, exit code, ledger rows, `_render_results`) | changes: D1, D2 |
| `.claude/agents/done-checker.md` | changes: D5, WARN in the status list. Condition count unchanged |
| implement-ticket.js Verify (prompt, `DONE_SCHEMA`, `classifyChecklistFailure`) | unchanged: reads the agent's checklist; D5 keeps it in schema |
| implement-ticket.js Finalize (`finalizeFailures`) | unchanged: filters `FAIL`, so a WARN no longer returns FINALIZE_INCOMPLETE; ledger covered by D4 |
| implement-ticket.js Document-Update doc-staleness gate | unchanged: a separate gate, still blocks |
| `gate_cli.py finalize_selfcheck` | unchanged: prints the aggregate as JSON |
| `post_native_run_check.py` | **behaviour changes**: it reads the CLI exit code, so a native run with no working_log row, or unmigrated artifacts, now passes the backstop. It now also prints the checker's WARN lines, and its docstring is updated |
| `classify_checklist_failure` | unchanged: FAIL only |
| `post_close_check.py` (conditions 2, 3, 5, 8) | unchanged: calls `check_*` directly and is report-only; condition 8 lists blocking rows only |
| `done_checker_audit.py` | unchanged: reads stored_artifacts itself, no condition results |
| `gate_ledger.py` | changes: D3 |
| `gate_verdicts.py`, `validate.py` | changes: D2 (validate.py follows `validate_record`) |
| `generate_retro.py` Gates section | unchanged: counts verdicts and blocks |
| `backstop_adjudicate` | unchanged: skips blocking rows; a WARN no longer fails the backstop |
| agent_replay/defect_detectors, artifact_requirements_extractor, gate_policy_extractor, monitoring_consolidation | unchanged: constants, comments or own detection, no statuses |
| investigator.md, doc-updater.md | not edited (keep-off list); false lines in the table below |

### Lines that are now false and were not edited (planner R5, owner route via the lead)
| Where | Line says | Proposed |
|---|---|---|
| `CLAUDE.md` "After Work" (l.111) | "exits non-zero on any failure, including `working_log_exactly_one_row`" | "exits non-zero on any FAIL; the working-log row, docs-coverage, staging-artifacts and migration checks only report (WARN)" |
| `docs/guides/delivery_process.md` l.123 | "an attributed `src/` change fails it and names which" | "... warns on it and names which" |
| `docs/guides/delivery_process.md` l.165 | "`run_static_precheck()`'s PASS/FAIL/NA list" | "... PASS/WARN/FAIL/NA list" |
| `.claude/agents/doc-updater.md` l.100 | "will block the ticket if it never gets fixed" | "will warn at close if it never gets fixed" |
| `.claude/agents/investigator.md` l.113 | "and fails with `git status shows no changes ...`" | "and warns with ..." |
| `.claude/agents/investigator.md` l.159 | "while still hard-failing any sibling unconditional bullet" | "while still warning on any sibling ..." |
| `docs/architecture/doc_updater_agent.md` l.36, l.44 | "This is the actual backstop"; "still hard-fail if untouched" | "This is the deterministic cross-check (report-only)"; "still warn if untouched" |
| `docs/architecture/doc_updater_agent.md` l.166, l.171 | "the ticket blocks at `DOD_BLOCKED`"; "Verify's existing gate is what actually stops the ticket" | "the close reports WARN; it does not block"; "Verify reports it (WARN)" |
| `docs/ai/workflows.md` l.88 (found at close, not in the plan) | "`check_docs_to_update_coverage` remains the actual backstop overall" | "... remains the deterministic cross-check (report-only)" |
| `docs/ai/workflows.md` l.134 (found at close) | `FINALIZE_INCOMPLETE`: "`agent-working/stored_artifacts/` incomplete, `agent-working/staging_artifacts/` not cleaned, ticket not moved, or the working_log row is missing/duplicated" | "ticket not moved, or a stale registry; incomplete artifacts and a missing or duplicated working_log row only report (WARN)" |
| `docs/ai/system_overview.md` l.143-144 (found at close) | "returning `FINALIZE_INCOMPLETE` instead of `DONE` if the migration didn't actually land" | "... if the ticket move or registry entry didn't land (artifact migration and the working_log row only report)" |

## Test Summary
Result: 81 test files, 1539 passed, 1 skipped, 1 xfailed, 0 failed; mypy gate 0 new errors.
Run on head 3c790f62a, host slot from rpg-planner, 2026-12-12 22:38-22:43Z, pytest 9.2.0, mypy 2.4.1.
- 81 test files, one at a time: 1539 passed, 1 skipped (`tests/docs/test_doc_integrity.py`), 1 xfailed (`tests/docs/test_doc_path_existence.py`), 0 failed. Neither file is changed here. The list holds every `git grep` hit for the changed modules, `tests/agent_orchestration*/`, `tests/docs/` and the done-checker card's tests.
- ruff: the four changed source files have the same findings, by rule and count, as on main. New test functions add only annotation and docstring findings of the kind the test files already carry.
- mypy gate: 0 new errors (baseline 1332).
- `generate_registry.py --check`: in sync.
- AC1: `test_done_checker_report_only.py` (one case per check). AC2: blocking-condition cases there and in `test_post_native_run_check.py`. AC3: the ledger row is read back there.

## Files Changed
- `tools/gate_checks/done_checker_static.py`
- `tools/gate_checks/post_native_run_check.py`
- `tools/agent-monitoring/gate_verdicts.py`
- `tools/agent-monitoring/gate_ledger.py`
- `.claude/agents/done-checker.md`
- `docs/agent-monitoring/schema.md`
- `docs/ai/agents.md`
- `docs/ai/ticket-lifecycle.md`
- `tests/tools/test_done_checker_report_only.py` (new)
- `tests/tools/test_done_checker_static.py`
- `tests/tools/test_post_native_run_check.py`

## Completion Summary
The five bookkeeping checks now report `WARN` and no longer fail a close; their gate-ledger rows record the real result. Every other condition still blocks, and implement-ticket.js is unchanged. A native run that lacks a working_log row or migrated artifacts now passes `post_native_run_check`, which prints the warnings. 
Known gap: CLAUDE.md, delivery_process.md and a few other docs still say these checks block; the lines are listed in the ticket.
