---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY
phase: open
date: 2026-12-08
tags: [delivery, process-improvement]
---

# TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY

## Title
Five bookkeeping close checks report instead of blocking, and their outcomes still go to the gate ledger

## Status
INPROGRESS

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
None.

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

## Test Summary

## Files Changed

## Completion Summary
