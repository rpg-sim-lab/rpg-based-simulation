---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF
artifact_type: test_plan
tags: [cognition]
---

# Test Plan

Written before any run. Run record (added at close): scene file 22 passed on 402e1f08b (q842); unit, architecture, mypy, health and import contracts on 56f9da11a (q834). The ticket's Test Summary has the counts.

- T1 `tests/unit/content/test_errand_settings.py`: loads; a changed value changes the catalog fingerprint; unknown act or place class refused.
- T2 `tests/unit/engine/test_errand_step.py`: each end (done, refused, gone, way closed) with its status and `ProjectEnd`; no end while walking or before `look_ticks`; `last_moved_tick` None; rest window boundaries; supersede and suspension ends do not rest a place; `node:`/`building:` target yields no INTERACT or door act.
- T3 `tests/unit/ai/goals/test_curiosity_scorer.py`: no drive = 0; bid within 20..45; eligibility (age, start knowledge, reach, resting); order feared/distance/id; live record keeps its place; reads memory only (a building in the world but not in memory is never chosen).
- T4 `tests/mechanic_scenarios/test_a_body_sets_out_for_a_place_it_knows.py`, real kernel, `run_scenario` / `run_with_control` from `tests/helpers/scenario.py`, staging before the first tick only. Two kinds (a commoner body and a merchant body; if both are one species, a second species with a staged `drive_profile_id`). Fed, rested, noon, calm regions.
  - knows a far place beyond sight: arrives, ends ARRIVED. Control: same body with that place removed from memory never sets out.
  - same with a drive profile without curiosity (control).
  - remembered building removed from the world at staging: ends PLACE_GONE and the place is forgotten.
  - two far places: visits one, then the other, and not the first again that day (pins no stall and the rest).
  - a node place: arrives, harvests nothing.
  - hunger or a threat takes the body off the walk.
- T5 second option row (`visit_node`) injected through the catalog, no code change: the body walks to a node. Control: without the row it does not. (How to inject a row in a scene is unverified; fallback is a settings object patched in a rule-off context.)
- Way closed is unit-level only (T2); a kernel scene for it is not planned.

Existing to run: `tests/unit`, `tests/integration`, `tests/mechanic_scenarios`, `tests/tools`, `tests/architecture`, mypy, code-health gate. Likely to move: own-land scenes, `test_a_body_with_goods_and_no_goal_stays_where_it_is.py`, villager behaviour scenes, pinned hashes.
