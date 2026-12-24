---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE
artifact_type: test_plan
date: 2026-12-24
tags: [cognition]
---

# test_plan: TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE

## Tests

| Point | Test | On the code before |
|---|---|---|
| 1 | eviction keeps the answered report, the oldest other goes | fails |
| 1 | kernel scene, guard and guild hero, seven cries, list of four | fails for both |
| 1 | control with three cries | passes on both |
| 2 | the relation is asked at the report's place (a read check, no outcome) | fails |
| 3 | nobody who struck the victim gets a report | fails |
| 3 | a witness that sees only the earlier attacker names it | fails |
| 3 | a witness that sees both names the last hit's attacker | passes on both, by design |
| 4 | state hash after every tick, sequential against two workers, by night and by day | passes on both; fails by day when the worker's known attackers of an ally are blanked |

## Proof Plan

One real-kernel scenario with default flags and a control, run with `run_with_control`. Two archetypes hold the list. Both are human: only humans declare a `defend_weight`, so no second species can answer a cry.
