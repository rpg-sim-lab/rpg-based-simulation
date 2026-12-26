---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN
artifact_type: test_plan
tags: [cognition]
---

# Test Plan — TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN

## PR A (steps 1-3)

| Step | Test | Proves |
|---|---|---|
| 1 | tests/unit/content: errand and curiosity settings load, fingerprint moves with a value; existing scorer tests and errand scene unchanged in expectations | split, same behaviour |
| 2 | test_errand_step: WAY_CLOSED does not rest; test_curiosity_scorer: refused place not bid | refusal |
| 3 | strategic: 20 rejections end REJECTED_OUT with a tick, for more than one kind; errand place rests; blockers are not re-written; test_project_end_sites passes | typed backoff |

## PR B (steps 4-8, stacked on PR A)

| Step | Test | Proves |
|---|---|---|
| 4 | ground target not PLACE_GONE while cells remain; searched out ends; refused leg does not end; look cases as before (WAY_CLOSED only for a non-moving act); position moves under one id | second target form |
| 5 | found / time spent / rest; suspended and resumed within its time; checkpoint round trip; None brief leaves the canonical dict as before | record |
| 6 | curious walker marks; wanderer with no errand marks nothing; hunger marks as before. One unit row: a hungry body skips a cell that a curious walk marked, and does not skip one walked through at night without sight | marks |
| 7 | ranking deterministic and default order unchanged; bravery raises the bid; no drive no bid; held leg stable, read from the objective's `target_position` | option |
| 8 | tests/mechanic_scenarios, real kernel, default flags, two species with the two existing curious profiles: finds and stops. Condition 1: the body finds a place it did not know AND afterwards that place is in its known places and can be the target of a visit (the visit option candidates it once `stale_ticks` have passed). Condition 2: the control without the drive never leaves. Also: hunger and a threat each take the body off the walk; same seed twice equal | AC |

Before review of each PR: tests/unit/{ai,engine,content,strategic,core}, the errand and search scenes, tests/architecture, mypy, code-health and import contracts; each host run is a slot ask. SimQ: behaviour moves, so an anchor sample or the planner's ruling against it.
