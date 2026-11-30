---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS
artifact_type: test_plan
tags: []
---

# Test plan

Written before the work (2026-11-30, at the start of the ticket). Outcome at close: the executed read ran (class (b) for both newborns; rules (a) and (c) 0 ticks), the fix is one line in `arrived_in_area`, and the owner decisions are #715 7272971741 (pinned row) and #715 7277401976 (strict xfail on the deliberate-attacks test); see the ticket's Implementation Notes and Test Summary. Lines below that say NOT RUN were true when written.

Written before the first run (2026-11-30, rpg-implementer-3); nothing run. Per the designer's ruling 9663f631. The ab05828b six splits are WITHDRAWN (rule (a): 0 ticks). tests/unit/engine/test_move_completes_on_arriving_in_its_area.py:
1. `SAFETY_PRESSURE_RETREAT` joins the parametrized within-a-tile group: ends within a tile of its point and not three tiles away (fails on main). It is removed from the "move without an area" list, where it stood as a pinned example (owner decision #715 7272971741).
2. Fractional point (40, 14.13): ends from (40,15), (40,14) and (41,14); does not end from (41,15) or (40,16) (fails on main).
3. A point equal to the own tile ends at once.
4. Both dispatchers (executor `_entity_move_updates` and `default_simulation_worker`) give the same completion update (idle task, target cleared); a flight still short of its point is held, task untouched.
5. Controls: AVOID_HOSTILE and PANIC_RETREAT unchanged; a move with no reason unchanged; ARRIVAL_ENDS_MOVE_REASONS still {KEEP_DISTANCE, FLEE_THREAT}.
6. Own job (its own S9, after the build): read script 973d46f3 unchanged on a fresh archive of the branch; bars per newborn: (i) the SAFETY_PRESSURE_RETREAT move is gone from the state after the first state within one whole tile of its target; (ii) eval calls >= 2 while alive for at least 11 ticks after that state; (iii) no 3 consecutive states of the same held SAFETY move within a tile of its target; wrapped hash = plain hash. Non-vacuity: at least one newborn gets the flight and reaches its point. Survival is REPORTED, never a bar.
Pins: worlds where this reason occurs will move. Each moved pin comes to the designer first with its first differing tick and the held SAFETY move that ended there; a repin is an owner ask. Gates: tests/unit/engine, tests/mechanic_scenarios, tests/architecture, checkpoint/digest by name, mypy, health, contracts.
