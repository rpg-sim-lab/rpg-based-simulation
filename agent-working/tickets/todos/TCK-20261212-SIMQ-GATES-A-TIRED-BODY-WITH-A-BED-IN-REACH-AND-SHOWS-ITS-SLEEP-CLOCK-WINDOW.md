---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-GATES-A-TIRED-BODY-WITH-A-BED-IN-REACH-AND-SHOWS-ITS-SLEEP-CLOCK-WINDOW
phase: open
date: 2026-12-12
tags: [simulation-quality, observability]
---

# TCK-20261212-SIMQ-GATES-A-TIRED-BODY-WITH-A-BED-IN-REACH-AND-SHOWS-ITS-SLEEP-CLOCK-WINDOW

## Title
SimQ gates a tired body with a bed in reach, and shows the share of sleep inside its kind's clock window

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
Slices 2 and 3 of TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING; slice 1 (events and counts) is done. Filed at that ticket's close.

## Scope
1. A gate row: no living body at or past the sleep line for more than K ticks while a bed it can use is in reach. "A bed it can use" is the engine's own admission test (`admits_at` for REST), not a copy.
2. Report-only: share of sleep inside the kind's fixed clock window (after the day/night change).
3. Report-only: the counts agree with the day/night kit on one gate world.

## Out of Scope
- Balance tuning of weights; a new pillar.

## Acceptance Criteria
- The gate row fires on a seeded case and not on a gate world where no bed is in reach.
- The clock-window share appears per species in a run's output.
- Sleep, collapse and death-while-asleep counts agree with the day/night kit on one gate world, or each difference is explained.

## Related Tickets
- TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING/plan.md

## Related Code Areas
- src/observability/sleep_ledger.py, src/engine/lodging.py, src/engine/service_admission.py

## Assumptions / Open Questions
- K is a planner default until a run.
- Refused arrivals and settlement refusals carry no typed reason; counting them needs an engine change.

## Durable state, lifecycle and clocks
No new engine state expected.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P3.** A new SimQ gate; no larger SimQ build (8052302838).

## Test Summary

## Files Changed

## Completion Summary
