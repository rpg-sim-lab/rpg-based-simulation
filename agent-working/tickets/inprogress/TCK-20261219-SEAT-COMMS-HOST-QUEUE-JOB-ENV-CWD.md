---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD
phase: open
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD

## Title
Per-job cwd and an environment allow-list for host-queue jobs

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C3c (rpg-planner objection). Run each job in its worktree as cwd with an allow-listed environment that keeps HOME, PATH, LANG, XDG_RUNTIME_DIR, DBUS_SESSION_BUS_ADDRESS and the *_WANT variables. rpg-planner reviews; dry run of one real measure kit (measure kits live in /mnt/data2/rpg-measure/<topic>/, not a worktree).

## Out of Scope
The port itself.

## Acceptance Criteria
AC1: one real measure kit and one planner-path pytest job dry-run clean. AC2: rpg-planner review cited.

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
Jobs inherit the runner's cwd and environment.

## Approach
Allow-list with a measured dry run.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
