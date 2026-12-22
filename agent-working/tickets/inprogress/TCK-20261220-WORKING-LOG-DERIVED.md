---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-WORKING-LOG-DERIVED
phase: inprogress
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-WORKING-LOG-DERIVED

## Title
R8: working_log.csv is hand-appended on every close: derive it from done/ tickets and closure records

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Retire row of owner #1093 7884291197 (bundle 2); follows the owner's 7-step retirement contract: cost, replacement + source, proof normal + failure, parallel run where practical, nothing required lost, retire, tested rollback. Filed by agent-working-planner-u24.

## Scope
Option B of the plan (staging_artifacts/TCK-20261220-WORKING-LOG-DERIVED/plan.md), chosen by agent-working-planner-u24 on 2026-12-22. The writer stays. One read_working_log_rows() (CSV rows, then pending shard rows, voids applied, no row twice, reusing parse_pending_working_log_shards) and the CSV-only readers moved to it: knowledge_search.py, ticket_stats_report.py, epic_staleness_check.py, validate_working_log.py's done-ticket coverage check, and by an --export print: concern-investigator.md, create-tickets/SKILL.md, done-checker.md. No new committed file, no closure record schema change, no writer change.

Left on the CSV alone, with reason:
- working_log_duplicate_check.py and working_log_content_duplicate_check.py: their ceilings are pinned counts on the CSV.
- monitoring_integrity_backlog_check.py: pinned backlog counts on the CSV.
- closure_view.py --unrecorded-since: unchanged by the planner's choice.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. A row that exists only in a shard is returned by each moved reader, one test per reader.
2. A voided row is not returned; a row in both the CSV and a shard is returned once; two real rows of a reopened ticket both stay.
3. Before and after counts on the real data are recorded: the difference equals the pending shard rows, any other difference is listed.
4. Revert is one git revert, with no data to migrate.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/working_log_writer.py, tools/agent-monitoring/record_hand_orchestrated_closure.py, tools/gate_checks/done_checker_static.py, tests/tools/

## Assumptions / Open Questions
CLAUDE.md wording for this row goes in TCK-20261220-CLAUDE-MD-RETIRE-WORDING (one owner diff), not here. The row is on the owner's retire list (#1093 7884291197): the planner tells the lead that the writer stays; do not close this ticket before that answer.

The scope and acceptance criteria were replaced on 2026-12-22 because the original AC1 cannot be met: `summary` matches another source on 0 of 66 rows since the first closure record (investigation.md). Original text:
- Scope: A generator builds the working log view from done/ tickets + closure/run records; append_working_log_row() and the closure tool stop writing once the generated view matches the CSV for all rows since a cut date; done-checker's working-log condition reads the derived view.
- Acceptance Criteria: 1. Generated view == existing CSV for every row since the cut (diff recorded). 2. Missing/odd rows listed, none silently dropped. 3. done-checker condition still WARNs on a ticket without a closure record. 4. Rollback: writer re-enabled by one flag, tested.

## Durable state, lifecycle and clocks
The CSV becomes a generated file (regenerated on demand); its sources are the tickets and closure records.

## Problem
12 WORKING-LOG defect tickets (CRLF, union duplication, row loss, reopen).

## Approach
Derive, compare in parallel, then stop the writer.

## Revert Path
Re-enable the writer flag; the CSV is still in git.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
