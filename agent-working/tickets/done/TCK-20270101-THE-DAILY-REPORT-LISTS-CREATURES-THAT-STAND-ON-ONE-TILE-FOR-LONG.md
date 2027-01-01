---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG
phase: done
date: 2027-01-01
tags: [testing]
---

# TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG

## Title
The daily world report lists creatures that stand on one tile for long

## Status
DONE

## Tier
standard

## Type
observability

## Priority
P3

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Source: rpg-designer with testing-planner, 2026-12-30. Status: in work.

A hand count after each daily batch finds creatures that stay on one tile for more than 1,000 ticks although they have a goal. The report does not show them: its row "Stuck, looking for a way" counts one kind of goal only and missed two such cases.

## Scope
- A small table in section 3, "World at a glance": one row per goal and kind of creature with the number of long stands, how many were mostly at night, in how many the body lost health (rpg-designer's wish), the longest, and where to find that one (world, seed, body, first tick). At most ten rows; the number of all stands is in the sentence above it.
- **A stand**: the body is alive, holds a goal that is not one of rest (the activity row "Rest and heal"), is not lodged and stays on one tile. A step, no goal, a rest goal, a bed, a hit given or taken, death and the end of the run close it. It is long above 1,000 ticks. Its goal is the one it held for most of it.
- The limits (1,000 ticks, ten rows) are data, beside the other limits of the report.

## Out of Scope
An alarm, an effect on the stability score, and mending the causes.

## Acceptance Criteria
- A made-up record with a stand of the limit and of one tick more, a rester, a lodger, a body without a goal, and a fighter gives the numbers worked out by hand; so does one stand with two goals, one at night, and one still open at the end.
- On the stored records of batch 53050047176 the table holds 30 stands: town_return human 12 (0 mostly at night, 0 lost health, longest 1,313), hunger orc 8 (8, 0, 1,209), hunger small plant eater 6 (2, 6, 2,857), hunger goblin 4 (3, 2, 1,309). testing-planner runs this.
- rpg-designer has read the table once.

## Related Tickets
- TCK-20261120-A-TOWN-RETURN-PROJECT-NEVER-COMPLETES-WHEN-ITS-TARGET-IS-REACHED (one known cause)
- TCK-20261229-A-LONG-STEP-READS-AS-STANDING (a long step is not a stand)

## Related Docs
- docs/testing/nightly_batch_runbook.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
`tools/test_architecture/nightly_batch_activity.py`, `daily_report_sections.py`

## Assumptions / Open Questions
- The three stands of the hand count over 1,000 ticks: body 13 of sandbox_world seed 43 (1,009) is in the table; body 64 of frontier_extended seed 43 (1,659) held no goal; body 11 of resource_dense_basin seed 43 (1,080) held its goal for 960 ticks only.
- The record does not say whether a body works: `work_kind` was ENTITY_ACT or ENTITY_MOVE in every row of that batch. So a body that works or eats on one tile counts while it holds its goal, and the table says so.
- A search for food pauses in the dark on purpose (#1093 7607115406), so the night column is needed to read the table.
- Night is taken from the run's tick: in the batch the world clock starts at 0 with it.

## Problem
A creature that stands still for most of a day is a sign of a broken goal, and no page shows it.

## Approach
Sum the stands while the review record is read for the activity table, as the other numbers of that table are.

## Durable state, lifecycle and clocks
N/A: no game state; the numbers live in one run's summary.

## Revert Path
Revert the pull request.

## Implementation Notes
- `nightly_batch_stand.StandSum` holds one open stand per body; `Activity` feeds it each living tick and both bodies of a `fight` mark. The block is the `stands` key of `activity`, made only when `is_night` is handed over; the shard hands over `src.core.calendar.is_night`.
- A step closes the stand and the next begins on the tick of the step; the same holds for the tick of a blow.
- One change to the plan: the sentence above the table says "N times a creature held a goal and stayed on one tile ..." and not "N creatures", because N counts stands and one creature can have several.
- Added after the first build: the column "Lost health", which the scope asks for (rpg-designer's wish).
- Criterion 2: testing-planner ran the table on the stored records of batch 53050047176 and counted the stands with a separate script; every cell is equal to the one in the criterion.
- Criterion 3: rpg-designer read that table on 2027-01-01 and asked for no change.

## Test Summary
- New `tests/unit/tools/test_nightly_batch_stand.py` and `test_daily_report_stand.py`, with hand-worked numbers.
- `tests/static`: 254 passed. Code health check and import contracts: pass.
- Queued check q1443 on 29838eaff8 (all tests of the daily report and the batch, the gate baseline tests, `tests/static`): 515 passed; mypy clean on the changed modules.

## Files Changed
- `tools/test_architecture/nightly_batch_stand.py` (new), `daily_report_stand.py` (new)
- `tools/test_architecture/nightly_batch_activity.py`, `nightly_batch_record.py`, `daily_report_sections.py`
- `tools/test_architecture/nightly_batch/daily_report_activity.yaml`
- `docs/testing/nightly_batch_runbook.md`
- `tests/unit/tools/test_nightly_batch_stand.py` (new), `test_daily_report_stand.py` (new)

## Completion Summary
The daily report lists the creatures that held a goal and stayed on one tile for more than 1,000 ticks, by goal and kind, with how many were mostly at night, how many lost health and where to find the longest.
