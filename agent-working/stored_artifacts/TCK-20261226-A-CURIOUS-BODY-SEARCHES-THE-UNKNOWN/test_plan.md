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

| Step | Test | Proves |
|---|---|---|
| 1 | tests/unit/content: errand and curiosity settings load, fingerprint moves with a value; existing scorer tests and errand scene unchanged in expectations | split, same behaviour |
| 2 | test_errand_step: WAY_CLOSED does not rest; test_curiosity_scorer: refused place not bid | refusal |
| 3 | strategic: 20 rejections end REJECTED_OUT with a tick, errand place rests, resolve_blocker stamped; test_project_end_sites passes | typed backoff |
| 4 | ground target not PLACE_GONE while cells remain; searched out ends; refused leg does not end; look cases as before; position moves under one id | second target form |
| 5 | found / time spent / rest; checkpoint round trip; None brief leaves the canonical dict as before | record |
| 6 | curious walker marks; no mark without food sight; wanderer with no errand marks nothing; hunger marks as before | marks |
| 7 | ranking deterministic and default order unchanged; bravery raises the bid; no drive no bid; held leg stable | option |
| 8 | tests/mechanic_scenarios, real kernel, default flags, two kinds: finds and stops; no-drive control stays; hunger and a threat each take the body off the walk; same seed twice equal | AC |

Before review: tests/unit/{ai,engine,content,strategic,core}, the errand and search scenes, tests/architecture, mypy, code-health and import contracts; each host run is a slot ask. SimQ: behaviour moves, so an anchor sample or the planner's ruling against it.
