---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE
artifact_type: test_plan
date: 2027-01-01
tags: [testing]
---

# Test plan

## Proof Plan
- level: unit
- proof kind: counts worked out by hand on a made-up record, and one page from a made-up summary
- oracle source: the plan's rules; for the formula the `scores` in `first_test_result.yaml`
- expected effect: one new part in the daily report, nothing else changes
- selected commands: the queued check in the rulings

| What | Test (`tests/unit/tools/test_nightly_batch_power.py`, `test_daily_report_power.py`) |
|---|---|
| formula | the stats five bodies had in the arena fights (its result page) give the scores written in the yaml, within half a percent; today's bodies do not, because the level-up rules changed after the fights |
| formula | no attack gives 0; a graze of 1 or a missing stat gives no score |
| fights | the struck body hits back and a second start event is written: one fight, begun by the first striker |
| fights | a pause of exactly the limit keeps the fight, one tick more parts it; a death ends it |
| fights | a third body strikes one of the two: helped, out of `began` and `winners`, in `began_helped` |
| fights | killed by a hazard or by a third body: no winner |
| judged | the first start event comes after a wound: not judged, but counted in `fights` |
| buckets | each limit from both sides; equal scores; a score of 0 |
| health | current health is used at the start, full health at the end |
| fill | one made-up run through `power(...)`: the block equals the numbers by hand; a broken event file gives `not_read` and leaves the cell's other numbers |
| page | the tables and the watch line as text; no block, all `not_read`, a kind with no living bodies |
| growth | the added sentence is there |
