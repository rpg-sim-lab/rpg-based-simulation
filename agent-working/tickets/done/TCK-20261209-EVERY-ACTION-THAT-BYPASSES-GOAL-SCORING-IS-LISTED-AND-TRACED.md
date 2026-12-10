---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED
phase: done
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED

## Title
Every action that bypasses goal scoring is listed and traced

## Status
DONE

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

## Problem
Several tactical paths (flight guard, rest, reflexes) pick an action without goal scoring, and no record said which fired or what goal they preempted.

## Approach
A typed ReflexId/ReflexInput/PreemptedGoal (src/core/reflex_id.py) is passed at each bypass site; a write-only trace under flag OBS_REFLEX_TRACE (default off) records each firing. No state, RNG or clock. Docs, parity rows and mechanisms.yaml list every path.

## Revert Path
Revert the PR; the flag is off by default, so turning it off already removes all trace output.

## Implementation Notes
Reflex sites in src/engine/tactical*.py take a gate parameter; writer extended in goal_choice_trace_writer.py. Pins scope_files 411 -> 413 and unbound_files 279 -> 276 (owner #1045 7574512073; rpg-planner decision). Ruff I001 fixed at a8128e608; code-health rc=0 (OK: 2 new, 2 worse vs baseline, report only).

## Test Summary
Equality run v4 3/3 PASS: canonical state hash equal with trace on vs off (no behaviour change AC met). New tests: test_reflex_trace.py, test_reflex_trace_sites.py, test_reflex_trace_kernel.py.

## Files Changed
25 files vs main: src/core/reflex_id.py, src/engine/tactical*.py, src/observability/cognition/{reflex_trace,goal_choice_trace_writer,decision_trace_writer}.py, config.py, docs (mechanics 04, contract, observability guide), parity yaml x2, mechanisms.yaml, 3 test files + 2 edited.

## Completion Summary
Done: every bypass path listed and traced, no behaviour change. Reworking reflexes into goal scoring remains for the cognition milestone.
