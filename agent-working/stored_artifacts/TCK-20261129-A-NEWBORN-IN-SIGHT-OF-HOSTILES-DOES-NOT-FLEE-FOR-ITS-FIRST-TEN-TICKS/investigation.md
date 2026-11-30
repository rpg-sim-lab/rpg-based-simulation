---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
artifact_type: investigation
tags: []
---

# Investigation: why a newborn in sight of hostiles stood idle for up to ten ticks

Source: designer ruling drafts/rpg-designer-newborn-flee-ruling.md (sha256 7b668cf8), traces diag_calib/trace2_{a_main,b_calib}.json (executed by the designer's recount; pre-3b).

- Cause (inspected, not yet executed on main after 3b): `DeterministicScheduler._throttled` (src/engine/scheduler.py) keeps an idle ENTITY_ACT body out of the brain unless (tick + id) % 10 == 0. A newborn enters as an idle body, so it first decides on its cadence turn. All four newborns acted right after their first cadence tick (waits 0, 9, 0, 9 ticks); three chose SAFETY_PRESSURE_RETREAT at their first decision. There is no newborn exception and no grace window.
- AGENCY-07 stays (R1): no flee on sight. The fix only moves the first decision to birth_tick + 1.
- Timing fact to check in the read: a birth is stamped tick T (120) and the body first exists in state T + 1 (121); the scheduler runs in state 121 with state.tick == 121 == birth_tick + 1.
- First executed step still open (needs the host slot): newborn 40's present_threat_terms on its first state on main after 3b, via /mnt/data2/rpg-measure/newborn_flee/read_first_state.py (written, NOT RUN). If the terms are empty, staying is the law there and the kernel scenario for test 3 needs a hostile with a term.
- R3 (a held safety retreat makes no distance) is split into TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS.

## Executed read (2026-11-30, main a6500f95e, /mnt/data2/rpg-measure/newborn_flee/read_main.json; branch 4840784e2 in read_branch.json)
Terms below are UNCAPPED (10 perceived bodies each; the decision uses perceived_neighbours' cap of 5), so OUTMATCHED in particular may not hold under the cap. A re-read with the cap is SKIPPABLE.
- State tick 121 == birth_tick 120 + 1 for both newborns.
- Newborn 39, first state t121: 8 threats (ids 1, 2, 3, 5, 7, 8, 10, 13), terms TARGETED, CLOSING. First changed state t122: ENTITY_MOVE SAFETY_PRESSURE_RETREAT (wait 0); its t122 list also has 8 threats.
- Newborn 40, first state t121: 8 threats (ids 1, 2, 3, 5, 7, 8, 10, 13), terms TARGETED, CLOSING, OUTMATCHED. First changed state t131 on main: ENTITY_MOVE SAFETY_PRESSURE_RETREAT (wait 9); its t131 list has 6 threats (ids 1, 5, 7, 8, 10, 13), terms TARGETED, CLOSING.
- On the branch, newborn 40 changes at t122 (wait 0); terms at t121 are the same as on main.

Written before implementation (the plan and expectations); the executed read and results were added 2026-11-30 and are dated above. Moved to stored_artifacts at close.
