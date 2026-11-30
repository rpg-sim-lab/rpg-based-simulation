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

Written at close: not yet; this file is a pre-implementation record.
