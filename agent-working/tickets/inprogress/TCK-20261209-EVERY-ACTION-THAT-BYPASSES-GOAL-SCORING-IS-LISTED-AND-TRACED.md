---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED
phase: open
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED

## Title
Every action that bypasses goal scoring is listed and traced

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Owner direction (#1045 7548260204, 7548291017): every action should come from the brain; inventory the fixed reflex paths now, rework them in the cognition milestone. This ticket lists every path that bypasses goal scoring and traces each firing, with no behaviour change.

## Scope
Inventory (done, v2), typed reflex-id trace under flag OBS_REFLEX_TRACE (default off), docs, parity rows, tests, digest-equality run.

## Out of Scope
Reworking any reflex into goal scoring (cognition milestone). Any behaviour change.

## Acceptance Criteria
See staging plan.md and test_plan.md. Trace on vs off leaves the canonical state hash equal.

## Related Tickets
TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS

## Related Docs
docs/observability/goal_choice_trace_contract.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/staging_artifacts/TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED/

## Related Code Areas
src/engine/tactical.py and its helper modules; src/observability/cognition/; src/core/active_goal_choice_trace.py

## Assumptions / Open Questions
See plan.md.

## Durable state, lifecycle and clocks
None: the trace is write-only observability; no state, no RNG, no clock.

## Implementation Notes
Pending.

## Test Summary
Pending.

## Files Changed
Pending.

## Completion Summary
Pending.
