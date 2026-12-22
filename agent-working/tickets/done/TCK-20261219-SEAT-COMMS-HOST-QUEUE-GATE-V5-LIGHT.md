---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT

## Title
The ported runner sources busy_gate_with_light_jobs.sh instead of busy_gate.sh v4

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
agent-working/stored_artifacts/TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT/ (plan, investigation, test_plan): this ticket's work was done inside C3b, whose artifacts cover it.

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
The v6 runner sources `busy_gate_with_light_jobs.sh` (byte-identical to v5's) and ships `rpg_light.sh`; the v4 `busy_gate.sh` is no longer shipped. Done inside the C3b change (TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT); a static test pins the sourced gate.

## Test Summary
AC1: AC4 dry run q230 (rpg-planner-approved; evidence /mnt/data2/tmp-u24/awr/ac4/): a light pytest beside no heavy job read free (10/10), a fake measure read busy (24/24 alone, 11/11 beside a light job), both light jobs passed (56 passed, 1 skipped); one known one-second fail-closed blip in the teardown window, accepted by rpg-planner. Static test `test_the_light_gate_is_the_one_the_runner_sources` passes in q232, q234 and q237.
AC2: rpg-planner's citable code-review OK at 4a708766f (2026-12-22) and its acceptance of AC4 (q230).

## Files Changed
tools/sessions/host_queue/v6/host_runner.sh, rpg_light.sh, busy_gate_with_light_jobs.sh (via C3b).

## Completion Summary
The runner uses the v5-light gate; AC1 and AC2 met.
