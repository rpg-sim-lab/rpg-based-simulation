---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING
phase: inprogress
date: 2026-12-12
tags: [simulation-quality, observability]
---

# TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING

## Title
SimQ sees when bodies sleep, collapse, lodge and are refused a bed

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 10; src 150-400; layers 2

## Request Summary
From the SimQ audit (row 7, inns and lodging: GAP, inspected) and lane A's day/night plan (no scorer found for sleep or collapse, by reading). The day/night change makes sleep the biggest part of a body's day, and only a one-off kit can see it. Owner decisions #1093 7608097334 and 7608108357: SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades. Filed by rpg-planner.

## Scope
1. Typed events: sleep started and ended (place, debt at both ends, what ended it), collapse, lodged and left lodging, rest refused with its reason.
2. Run-ledger counts per kind: sleep ticks, collapses, deaths while asleep in total and per 1,000 sleep ticks, wakes by stimulus (hunger, hit).
3. Share of sleep inside the kind's fixed clock window, report-only.
4. A gate row: no living body at or past the sleep line for more than K ticks while a bed it can use is in reach.

## Out of Scope
- Balance tuning of individual weights.
- A new pillar (owner design choice).
- The day/night factor itself.

## Acceptance Criteria
- A run's output shows sleep, collapse and deaths while asleep per kind without a special kit.
- The counts agree with the day/night kit on one gate world.
- Every new event has a weight row (or is report-only, on purpose) and an event-ledger doc entry; the PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (its run signals)
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR/investigation.md

## Related Code Areas
- src/observability/, src/engine/lodging.py, src/engine/sleep_debt.py, src/simulation_quality/, config/simulation_quality/

## Assumptions / Open Questions
- K and any weight are planner defaults until a run.
- Added positive rows must declare a rate under the weights ticket's formula, so this comes after that ticket.

## Durable state, lifecycle and clocks
No new engine state. Run-ledger counters only (per run, reset at run start).

## Problem
Sleep, collapse and lodging leave no trace in a run's output, so a broken rhythm would pass every grade.

## Approach
Events and run-ledger counts first, then the gate row, then any scoring row.

## Revert Path
Revert the slice PR.

## Implementation Notes
Slice 1 (plan approved by rpg-planner 2026-12-12, with corrections): src/observability/sleep_ledger.py, a read-only observer wired beside RunLedger; six transition events (unscored), per-species counts from state in sleep_ledger_tally (keyed by species, not kind_group: kind_group merges human, elf, dwarf, goblin, orc, lizardfolk and troll into meat+plant+prepared, dragonkin, spider and wolf into meat, and slime, spirit and undead into none, so night and day kinds would be mixed; read from data/content/living), longest sleep per body and day, main-sleep start hour per kind. Known limit: a bed claim refused at settlement has no typed reason and is not counted. The body pass is not shared with StarvationRecorder. Not yet run. Slice 2 (gate row) and slice 3 (clock-window share, after the day/night PR) remain.

## Test Summary

## Files Changed

## Completion Summary
