---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN
artifact_type: test_plan
tags: []
---

# Test plan: dead body takes no passive heal

Outcome at close (2026-11-30): 23 tests in the file; red first 12 failed on main's src; the mutants are caught (guard 6, OLD_AGE 2, patch 2); full gate green except the known flake. Rows added after this plan was written: the same-tick update rows, the OLD_AGE and every-other-cause law rows, the helper row. The own job R1 to R3 is NOT RUN at close.

Written before the work (2026-11-30). New file tests/unit/engine/test_dead_body_takes_no_passive_heal.py, plus the monitor tests beside tests/unit/observability. Red first on a scratch copy of main.
1. H1 through `apply_generation` at max_hp 100 and 1000 for two heal periods, with a pass-through wrap of `apply.hp_gain` counting heal opportunities on a living control (> 0, so not vacuous): the dead body stays alive False, hp unchanged.
2. Control: a living hurt body heals on the same ticks, byte-identical to main.
3. Starving drain on a dead body at hp > 0: no drain, no second passive cause, one death record.
4. (b): the DIRECT bare hp_delta row on a dead body stays dead; `alive_set=False` and `alive_set=True` controls unchanged.
5. A body built with `initial_active=False` still activates (the 2.59 path).
6. The new law fires on main's H1 state and a hand-made one, is silent after the fix, and sees an INACTIVE body.
7. Mutants: drop site 1 (test 1 fails); drop site 2 (test 4 fails).
8. A starving LIVING body dies exactly once with the passive cause recorded; later life-due ticks write no second cause or record. Passes on main; a regression guard for the guard's placement.
Own job (separate S9): R1 states with a death record and alive True in 3 worlds x s42 x 5000 t (FIX 0; BASE 0 means NOT EXERCISED, stated); R2 living bodies' heal calls equal up to the first fork; R3 the flag's bodies equal R1's.
