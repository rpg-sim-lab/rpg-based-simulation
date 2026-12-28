---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-REFLEXES-AND-WHERE-GOAL-TIME-GOES
phase: open
date: 2026-12-12
tags: [simulation-quality, cognition]
---

# TCK-20261212-SIMQ-SEES-REFLEXES-AND-WHERE-GOAL-TIME-GOES

## Title
SimQ sees how often reflexes decide, and what goals bodies spend their time on

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 10; src 150-400; layers 2

## Request Summary
From the SimQ audit (rows 8 and 10: reflexes GAP, strategy PARTIAL, inspected). The reflex and goal traces exist behind flags that are off by default, and the owner's finding that goal time is survival and roaming with almost no ambition (12-07) came from a hand analysis. The cognition milestone needs this baseline. Owner decisions #1093 7608097334 and 7608108357: SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades. Filed by rpg-planner.

## Scope
1. Run-ledger tallies per kind: decisions made by a reflex, by reflex id; ticks by held goal kind.
2. A share row, report-only: goal time on survival, on searching and roaming, and on everything else.
3. Emit strategic_goal_changed (old, new, reason), or delete the COGNITION rule that reads it and was never fed.
4. Turn the goal and reflex traces on in the gate worlds only, if their size allows.

## Out of Scope
- Balance tuning of individual weights.
- A new pillar (owner design choice).
- Calling a high reflex share bad, or defining ambition: both need the owner, in the cognition milestone.

## Acceptance Criteria
- Every gate run shows the reflex share and the goal-time share per kind.
- The shares agree with the trace on one gate world.
- Every new event has a weight row (or is report-only, on purpose) and an event-ledger doc entry; the PR names its SimQ coverage.

## Related Tickets
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR/investigation.md

## Related Code Areas
- src/core/reflex_id.py, src/observability/cognition/, src/ai/goals/, src/observability/, src/simulation_quality/

## Assumptions / Open Questions
- Counting stays cheap: no per-decision event on the bus unless the plan shows its cost.
- Added positive rows must declare a rate under the weights ticket's formula, so this comes after that ticket.

## Durable state, lifecycle and clocks
No new engine state. Run-ledger counters only (per run, reset at run start).

## Problem
Nobody can tell from a run whether bodies think or only react, or whether they want anything beyond survival.

## Approach
Tallies first; scoring only after the owner defines what is good.

## Revert Path
Revert the slice PR.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P3.** The goal-time half is done by #1436 (counting the winning goal).

## Test Summary

## Files Changed

## Completion Summary
