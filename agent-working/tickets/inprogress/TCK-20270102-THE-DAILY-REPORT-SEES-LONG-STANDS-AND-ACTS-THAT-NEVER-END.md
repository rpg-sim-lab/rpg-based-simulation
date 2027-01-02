---
status: active
phase: open
date: 2027-01-02
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SEES-LONG-STANDS-AND-ACTS-THAT-NEVER-END
tags: []
---

# TCK-20270102-THE-DAILY-REPORT-SEES-LONG-STANDS-AND-ACTS-THAT-NEVER-END

## Title
The daily report tells bodies without needs apart in its long stands, and counts acts that are begun again and again

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Cut from TCK-20270102-CHANGING-GEAR-TAKES-TIME, where it was not built. More and more acts take time. An undead that stands for a day has nothing to do; a townsperson that does is stuck. And an act that is stopped and begun again from zero, over and over, looks like a busy body.

## Scope
1. The count of long stands gives bodies without needs (the undead) a number of their own.
2. A count of bodies that began the same act on the same target and had it stopped three times in a row, by act and by what stopped it, from the event `action_stopped` that exists.

## Out of Scope
Any change of behaviour; new events; SimQ weights.

## Acceptance Criteria
- Both numbers stand in the daily report; an older batch without the data shows a dash.
- A test with a made-up record for each: counted, and a control that is not.

## Related Tickets
- TCK-20270102-CHANGING-GEAR-TAKES-TIME
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION (same files: build them together, with the eating delivery)

## Related Docs
- docs/observability/review_record.md

## Related Stored Artifacts
None.

## Related Code Areas
The nightly batch's activity count and the daily report.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Implementation Notes
The event has no target and a normal end has no event, so the count joins `action_stopped` with the running action of the review record. No event changed.
"Without needs" is a species whose need profile has hunger and sleep "none". Not done: no run of a real batch cell was read with the new counts.

## Test Summary
`tests/unit/tools/test_daily_report_restarts.py` and the daily report tests; see the queued job named in the worker's report.

## Files Changed
`tools/test_architecture/` (nightly_batch_restarts, daily_report_restarts, the stand and metrics files), one new test file.

## Completion Summary
