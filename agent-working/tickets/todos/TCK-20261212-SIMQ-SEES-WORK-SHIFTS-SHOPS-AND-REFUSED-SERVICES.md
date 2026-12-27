---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-WORK-SHIFTS-SHOPS-AND-REFUSED-SERVICES
phase: open
date: 2026-12-12
tags: [simulation-quality, economy]
---

# TCK-20261212-SIMQ-SEES-WORK-SHIFTS-SHOPS-AND-REFUSED-SERVICES

## Title
SimQ sees shifts paid and unpaid, shop trades and refused services

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 10; src 150-400; layers 2

## Request Summary
From the SimQ audit (row 6, work, shops and door refusals: PARTIAL, inspected). No event is written when a building refuses a service, and ECONOMY reads `gold_transferred`, for which the audit found no literal emitter. P2 because economy depth comes after the RPG core (owner 11-24). Owner decisions #1093 7608097334 and 7608108357: SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades. Filed by rpg-planner.

## Scope
1. Events: service_refused (action, building kind, typed reason) and work_shift_paid / work_shift_unpaid.
2. Run-ledger counts of refusals by reason and kind; a producer for the gate's per-group coin flows (O5).
3. A world or scene that exercises refusals, so the events are proven live.
4. Check whether `gold_transferred` has an emitter; feed it or delete the rule.
5. Refused gathers (added 2026-12-27 from #1449): a daily or run count of `INTERACTION_CANNOT_GATHER` (a body worked a node whose item it may not gather). Today it is only a `rejections_delta` key; SimQ reads the population totals of rejections, not this key.

## Out of Scope
- Balance tuning of individual weights.
- A new pillar (owner design choice).
- Prices, wages and economy balance.

## Acceptance Criteria
- A refusal and an unpaid shift each appear in the run output with a typed reason.
- The gold_transferred rule is fed or gone.
- The refused-gather count is shown by kind of body; it stays near 0, and a rise means that some path still sends bodies to nodes they cannot use.
- Every new event has a weight row (or is report-only, on purpose) and an event-ledger doc entry; the PR names its SimQ coverage.

## Related Tickets
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR/investigation.md

## Related Code Areas
- src/engine/building_services.py, src/engine/work_shift.py, src/engine/shop_sale.py, src/observability/, src/simulation_quality/

## Assumptions / Open Questions
- Added positive rows must declare a rate under the weights ticket's formula, so this comes after that ticket.

## Durable state, lifecycle and clocks
No new engine state. Run-ledger counters only (per run, reset at run start).

## Problem
A town that turns everyone away looks the same as a quiet one.

## Approach
Events and counts, the exercising scene, then any scoring row.

## Revert Path
Revert the slice PR.

## Implementation Notes
- 2026-12-12 (lane B, read): a bed claim refused at settlement (`lodging._refused`: another claimant got the bed on the same tick) writes no typed reason, so TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING counts only the NO_BED_FREE refusals at first execution. Give `_refused` the typed reason here (one engine line).

## Test Summary

## Files Changed

## Completion Summary
