---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT
phase: open
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT

## Title
The ported runner sources busy_gate_with_light_jobs.sh instead of busy_gate.sh v4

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
files 2; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C3 gate-version note (C3b). Change only which gate the runner sources, after the port lands. rpg-planner reviews.

## Out of Scope
Any other runner change.

## Acceptance Criteria
AC1: a dry run of one measure kit and one light job beside it behaves as v5-light specifies. AC2: rpg-planner review comment cited.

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
The runner still uses busy_gate v4 while kits use the light-jobs gate.

## Approach
One-line gate switch with a dry run.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
