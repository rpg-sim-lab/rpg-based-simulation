---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS
phase: inprogress
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS

## Title
token_report gains tokens per changed line, PRs per day, peer-triggered share and start-pack size, attributes headless runs, and freezes a baseline

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C4. (1) Freeze the baseline now: run token_report for the two 6-day windows quoted to the owner and save agent-working/agent-monitoring/reports/seat-comms-baseline-2026-12-19.md (this step needs no code change; host slot asked like any run). (2) Add columns: tokens per changed line (src+data and all) per PR and per window, PRs merged per day, peer-triggered turn share in percent per seat kind, start-pack size. (3) Attribute headless sessions through the run records (session id to role, slot, ticket, phase) once C1 writes them; until then the heuristic. (4) A `planner_dispatch` trigger class for headless phase openings, reported beside peer_message. (5) `--compare-at <cut>` prints the four metrics side by side.

## Out of Scope
Changing token_report's existing tables; the C5 after-report itself.

## Acceptance Criteria
AC1: baseline file committed with the four metrics for both windows. AC2: each new metric has a fixture test. AC3: a -p transcript fixture (from the C1 spike) is attributed to role, ticket and phase, and its opening counts as planner_dispatch, not user.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC (parent); sequence in SEQUENCE.md of this folder.

## Related Docs
agent-working/staging_artifacts/TCK-20261219-SEAT-COMMUNICATION-EPIC/plan.md @ 19902700f; design_review_v1.md and design_review_v2.md in the same folder; docs/guides/cross_session_messages.md; docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
none

## Related Code Areas
tools/sessions/, tools/agent-monitoring/token_report.py, registries/session_roles.yaml

## Assumptions / Open Questions
The plan at 19902700f governs; any departure goes back to the planner before code.

## Durable state, lifecycle and clocks
N/A: no src change. Process state (run records, status lines, queue ledger) has its location and lifecycle in plan section 1.4 and C3.

## Problem
The token report cannot show the owner's four metrics, and headless sessions would fall into '(other sessions)' and count as user turns.

## Approach
Extend token_report; baseline first.

## Revert Path
Revert the commit; the baseline file stays as a record.

## Implementation Notes
Step (1) done 2026-12-19: baseline frozen in agent-working/agent-monitoring/reports/seat-comms-baseline-2026-12-19.md from host job q122 (rc 0, kit /mnt/data2/tmp-u24/awr/kits/c4_baseline_kit.sh sha256 e3ea17fc5808bb46...); raw outputs in /mnt/data2/tmp-u24/awr/c4. Steps (2)-(5) are held until the C1 spike gives a -p fixture.

## Test Summary

## Files Changed

## Completion Summary
