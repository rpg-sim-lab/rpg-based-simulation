---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING
phase: done
date: 2026-12-12
tags: [simulation-quality, observability]
---

# TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING

## Title
SimQ sees when bodies sleep, collapse, lodge and are refused a bed

## Status
DONE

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

Narrowed at close to slice 1 (rpg-planner, 2026-12-12); the rest is TCK-20261212-SIMQ-GATES-A-TIRED-BODY-WITH-A-BED-IN-REACH-AND-SHOWS-ITS-SLEEP-CLOCK-WINDOW.
1. Typed events: sleep started and ended (place, debt at both ends, what ended it), collapse, lodged and left lodging, a rest refused at its first execution.
2. Run-ledger counts per species: sleep ticks, collapses, deaths while asleep (and per 1,000 sleep ticks), wakes by what ended them, longest sleep per body and day, main-sleep start hour.

## Out of Scope
- Balance tuning of individual weights.
- A new pillar (owner design choice).
- The day/night factor itself.

## Acceptance Criteria

- A run's output shows sleep, collapse and deaths while asleep per species without a special kit.
- Every new event has a weight row or a reason for none, and an event-ledger doc entry; the PR names its SimQ coverage.
- Moved to TCK-20261212-SIMQ-GATES-A-TIRED-BODY-WITH-A-BED-IN-REACH-AND-SHOWS-ITS-SLEEP-CLOCK-WINDOW: agreement with the day/night kit on one gate world.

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

`src/observability/sleep_ledger.py`, a read-only observer wired beside `RunLedger`; six transition events (unscored); per-species counts from state in `sleep_ledger_tally`. Counts are keyed by species, not `kind_group`, which merges night and day kinds. The engine's sleep tests reach observability through `Kernel.sleep_rules` (`src/engine/sleep_debt.py::sleep_rules`), so no rule is copied. The body pass is not shared with `StarvationRecorder`.

Review fixes (rpg-planner fresh-eyes review): `hit` and `hunger` are read from the body before the tick; the refusal count is `rest_refused_at_start`; the tally is written with zeros whenever the recorder has the run's live header, so an absent tally means unknown.

Limits:
- `rest_refused_at_start` covers only a REST refused at its first execution (`NO_BED_FREE`, which also means "cannot pay"). A refused arrival at an inn (`WAY_CLOSED`) and a claim refused at settlement carry no typed reason and are not counted.
- A sleep broken by a meal counts as two, so "longest" is the longest piece.
- A body first seen asleep has no start event and is left out of longest sleep and start hour.
- SURVIVAL mode or a full queue can drop the tally.

## Test Summary

On head 1af7258c5 (before merging main f2c89cdaf): mypy gate OK; code-health OK; `tests/unit/observability`, `tests/integration/observability`, the worldbuilding strategy tests, the import boundary test and the event weight rows test serially: 1583 passed, 6 skipped, 2 xfailed, 2 failed. The two are `test_phase9_mining` (DuckDB out of memory) and pass when run alone.
On e7053a15f (before the facade move and the review fixes): parity schema check OK; architecture, simulation_quality and integration observability 1052 passed; other test files naming a changed module 363 passed; negative control (base recorder and weights) failed exactly the 2 expected.

## Files Changed

- src/observability/sleep_ledger.py (new), src/observability/event_recorder.py
- src/engine/sleep_debt.py (`sleep_rules`), src/engine/kernel.py (facade line)
- config/simulation_quality/scoring_weights.yaml, docs/event_ledger/entity.yaml
- tests/unit/observability/test_sleep_ledger.py (new)
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py (one OBSERVER entry, approved by rpg-planner: the ledger reads the building a body is already lodged in)
- docs/performance/wall_clock_inventory.{md,json} (regenerated)

## Completion Summary

Slice 1 done: a run's output now shows sleep, collapse, lodging, deaths while asleep and first-execution rest refusals. Not checked: agreement with the day/night kit (in TCK-20261212-SIMQ-GATES-A-TIRED-BODY-WITH-A-BED-IN-REACH-AND-SHOWS-ITS-SLEEP-CLOCK-WINDOW). `hit` is not a wake cause until the day/night change lands.
Known gap: the counts are not yet checked against the day/night kit.
Known gap: refused arrivals at an inn and refusals at settlement are not counted.
