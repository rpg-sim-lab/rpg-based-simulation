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
A generator builds the working log view from done/ tickets + closure/run records; append_working_log_row() and the closure tool stop writing once the generated view matches the CSV for all rows since a cut date; done-checker's working-log condition reads the derived view.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. Generated view == existing CSV for every row since the cut (diff recorded). 2. Missing/odd rows listed, none silently dropped. 3. done-checker condition still WARNs on a ticket without a closure record. 4. Rollback: writer re-enabled by one flag, tested.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/working_log_writer.py, tools/agent-monitoring/record_hand_orchestrated_closure.py, tools/gate_checks/done_checker_static.py, tests/tools/

## Assumptions / Open Questions
CLAUDE.md wording for this row goes in TCK-20261220-CLAUDE-MD-RETIRE-WORDING (one owner diff), not here.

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
