---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY

Read on main 913c4919a. implement-ticket.js, CLAUDE.md and delivery_process.md are not edited.

## Design

**D1. Downgrade in the two aggregates only.** `REPORT_ONLY_CONDITIONS` = working_log_no_row_yet, working_log_exactly_one_row, docs_to_update_coverage, staging_artifacts_complete, migration_complete. `run_static_precheck` and `run_finalize_selfcheck` turn FAIL into WARN for these names, with evidence prefixed `REPORTED, not failed: `. The `check_*` functions are unchanged, so detection and their direct callers are unchanged. A `reason` class is kept on a WARN row. The CLI exit code already counts only FAIL.

**D2. Ledger.** `gate_verdicts.SUB_RESULT_VALUES` gains `WARN` (today an unknown value drops the whole row). `sub_results` records `WARN`: not PASS, and told apart from the older blocking `FAIL` rows. The part's row has `verdict` FAIL when it holds any FAIL or WARN, and `blocking` true only for a real FAIL (the shape the post-close precheck row already uses).

**D3. `gate_ledger.py`.** `list --unresolved` shows blocking rows only, so a report-only row never appears there; a row with a real FAIL appears as today. Plain `list` gains a `report_only=<conditions>` suffix, else a report-only row reads like a block. `report()` and the retro count verdicts and blocks: no change.
Effect to accept: `derive_outcomes` treats any non-blocking row as the pass that follows a block, so an earlier blocking row resolves `fixed_and_rerun` once the same condition only warns.

**D4. Pipeline runs (no JS edit).** implement-ticket.js counts only `FAIL`, so its Finalize site row would say PASS with no sub-results, and the Verify precheck (a `python3 -c` one-liner) records nothing. So each aggregate writes its own non-blocking row when it has a WARN, under `Verify:` / `Finalize:done_checker_static.report_only` (`record_report_only=True` by default; `main()` passes False because it writes its own rows).
Alternative, an owner ask and Finalize only, at implement-ticket.js ~2236:
`const finalizeWarns = finalizeResults.filter(r => r.status === 'WARN')`
then in `pushStaticGate(...)`: verdict `finalizeFailures.length + finalizeWarns.length > 0 ? 'FAIL' : 'PASS'`, evidence `` `failures=${finalizeFailures.length} report_only=${finalizeWarns.length}` ``. Recommended: D4.

**D5. done-checker card.** `DONE_SCHEMA.checklist.status` allows only PASS/FAIL/NA, so a verbatim `WARN` cannot be returned. The card says: for a script `WARN`, write checklist status PASS with evidence starting `WARN (report-only): <script evidence>`, never add it to `failing_items`, and never re-judge that condition (checklist 4, 6, 7) to FAIL by hand. Alternative (owner ask): add `'WARN'` to the schema enum, `enum: ['PASS', 'FAIL', 'NA', 'WARN']`. Recommended: the card.

## Consumers (Scope 3)

| Consumer | Disposition |
|---|---|
| `done_checker_static.main` (CLI, exit code, ledger rows, `_render_results`) | changes: D1, D2 |
| `.claude/agents/done-checker.md` | changes: D5, WARN in the status list. Condition count unchanged |
| implement-ticket.js Verify (prompt, `DONE_SCHEMA`, `classifyChecklistFailure`) | unchanged: reads the agent's checklist; D5 keeps it in schema |
| implement-ticket.js Finalize (`finalizeFailures`) | unchanged: filters `FAIL`, so a WARN no longer returns FINALIZE_INCOMPLETE; ledger covered by D4 |
| implement-ticket.js Document-Update doc-staleness gate | unchanged: a separate gate, still blocks |
| `gate_cli.py finalize_selfcheck` | unchanged: prints the aggregate as JSON |
| `post_native_run_check.py` | **behaviour changes** (no code): it reads the CLI exit code, so a native run with no working_log row, or unmigrated artifacts, now passes the backstop. Docstring updated |
| `classify_checklist_failure` | unchanged: FAIL only |
| `post_close_check.py` (conditions 2, 3, 5, 8) | unchanged: calls `check_*` directly and is report-only; condition 8 lists blocking rows only |
| `done_checker_audit.py` | unchanged: reads stored_artifacts itself, no condition results |
| `gate_ledger.py` | changes: D3 |
| `gate_verdicts.py`, `validate.py` | changes: D2 (validate.py follows `validate_record`) |
| `generate_retro.py` Gates section | unchanged: counts verdicts and blocks |
| `backstop_adjudicate` | unchanged: skips blocking rows; a WARN no longer fails the backstop |
| agent_replay/defect_detectors, artifact_requirements_extractor, gate_policy_extractor, monitoring_consolidation | unchanged: constants, comments or own detection, no statuses |
| investigator.md, doc-updater.md | read in implementation; reword only a line that says the check blocks |

## Files
done_checker_static.py, gate_verdicts.py, gate_ledger.py, post_native_run_check.py (docstring), done-checker.md, docs/agent-monitoring/schema.md (sub_results/sub_reasons, the new gate ids), docs/ai/{agents,ticket-lifecycle}.md and docs/architecture/doc_updater_agent.md (one line each where they call these checks a backstop), tests.

## Follow-up owner ask (not edited here)
CLAUDE.md "After Work" says the CLI "exits non-zero on any failure, including `working_log_exactly_one_row`". That becomes false. Proposed: "exits non-zero on any FAIL; the working-log row, docs-coverage, staging-artifacts and migration checks only report (WARN)".

## Unresolved Questions
None.

## Planner rulings (verdict on 304840b37)
D4 and D5 approved. R1: the D4 write adds nothing to stdout and a failed write leaves results unchanged (tested). R2: a downgraded row's reason reaches sub_reasons (tested). R3: two backstop tests instead of a rename. R4: derive_outcomes effect accepted and written in the docstring and schema.md. R5: no edit to investigator.md, doc-updater.md or docs/architecture/doc_updater_agent.md; false lines listed in the ticket. R6: the card's tests and mirrors are in the Run list.
