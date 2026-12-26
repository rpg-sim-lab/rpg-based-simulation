---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-CAUSE-RECORD-SAYS-HOW-MUCH-HEALTH-A-HIT-LEFT
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-THE-CAUSE-RECORD-SAYS-HOW-MUCH-HEALTH-A-HIT-LEFT

## Title
The cause record says how much health a hit left

## Status
OPEN

## Tier
hotfix

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 3; src <20; layers 1

## Request Summary
An attack row names the damage and not the victim's health. Reading the daily batch 51853933233, the question "where does a wounded body's health come back from" could only be answered with a model. The victim's health after the hit, and its full health, answer it directly.

## Scope
1. The attack row gains the victim's health after the hit and its full health at that tick.
2. The fields are optional for readers, so older records still load; or the schema version rises.

## Out of Scope
- Positions (testing-planner's own change), misses, and any table in the daily report.

## Acceptance Criteria
- [ ] One real-kernel scenario with two kinds: each row's health equals the applied state's health after that tick's settlement, or the row's text says which moment it shows.
- [ ] State hashes are the same with the recorder on and off.
- [ ] A record written before this change still loads.

## Related Tickets
- TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- src/observability/cause_record.py

## Assumptions / Open Questions

- 2026-12-26 (testing-planner): once TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS is merged, each batch run keeps `nightly-batch-review-records-<world>` (14 days; fields in docs/observability/review_record.md): position, hp, goal and work of every body per tick, and fight and death marks. The victim's health at the end of a hit's tick can be read there. Before building this ticket, check whether that is enough (several hits in one tick, a level-up in the same tick); if so, close it without a build.
- Several hits in one tick: one health for the tick is enough.

## Durable state, lifecycle and clocks
No state; a recorded row only.

## Problem
Health in fights has to be modelled.

## Approach
Read the applied health when the row is built.

## Revert Path
Revert the commit; readers treat the fields as absent.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
