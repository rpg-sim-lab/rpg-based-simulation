---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG
phase: open
date: 2027-01-01
tags: [testing]
---

# TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG

## Title
The daily world report lists creatures that stand on one tile for long

## Status
OPEN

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
Source: rpg-designer with testing-planner, 2026-12-30. Status: open, not started.

A hand count after each daily batch finds creatures that stay on one tile for more than 1,000 ticks although they have a goal. The report does not show them: its row "Stuck, looking for a way" counts one kind of goal only and missed two such cases.

## Scope
- A short list in section 3, "World at a glance": the longest stands over 1,000 ticks, with kind, world, seed, first tick, length and goal, at most ten, and the number of all.
- A stand counts when the body is alive, has an active goal, stays on one tile, and is not asleep, resting, at work or in a fight. A body with `lodged_in` set sleeps in an inn and is left out.
- The limits (1,000 ticks, ten rows) are data, beside the other limits of the report.

## Out of Scope
An alarm, an effect on the stability score, and mending the causes.

## Acceptance Criteria
- A made-up record with a stand of the limit and of one tick more, a sleeper, a worker, a guest of an inn and a fighter gives the list worked out by hand.
- On the records of batch 53050047176 the list holds the three stands of the hand count over 1,000 ticks (1,659 a spirit in frontier_extended seed 43, 1,080 and 1,009 townspeople), or the ticket says for each why it is left out.
- rpg-designer has read the list once.

## Related Tickets
- TCK-20261120-A-TOWN-RETURN-PROJECT-NEVER-COMPLETES-WHEN-ITS-TARGET-IS-REACHED (one known cause)
- TCK-20261229-A-LONG-STEP-READS-AS-STANDING (a long step is not a stand)

## Related Docs
- docs/testing/nightly_batch_runbook.md

## Related Stored Artifacts
None.

## Related Code Areas
`tools/test_architecture/nightly_batch_activity.py`, `daily_report_sections.py`

## Assumptions / Open Questions
- The hand count looks only after a danger has passed; this list looks at all stands, so it may be longer.
- How the record names a body at work is settled in the plan.

## Problem
A creature that stands still for most of a day is a sign of a broken goal, and no page shows it.

## Approach
Sum the stands while the review record is read for the activity table, as the other numbers of that table are.

## Durable state, lifecycle and clocks
N/A: no game state; the numbers live in one run's summary.

## Revert Path
Revert the pull request.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None.

## Completion Summary
Not started.
