---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN
artifact_type: investigation
tags: []
---

# Investigation: dead body heals and reads alive again

Written before the work (2026-11-30); the "Written at close" section below is the close-time addition. Evidence is from lane A's executed repros on main 6d7b8f93c (out_heal.json, out_bare.json, out_b4.json, out_b4v2.json in /mnt/data2/rpg-measure/zero_hp_alive/); nothing re-run here yet.
- H1: a body dead at hp 1 (alive False, active False, death record COMBAT) heals +1 at generation 85 and reads alive True; repeats about every 96 generations (6 heals, 7 such states in 600; 30 and 31 at max_hp 1000). Living controls heal the same number of times, so the row is not vacuous.
- Cause (inspected): the passive branch runs for an inactive body on the lifecycle cadence (apply.py:112, :123); `hp_gain` refuses only hp <= 0 or full; the write is `alive=(new_hp > 0)`.
- Row b: a bare hp_delta with alive_set None on a dead body at hp 1, DIRECT into apply_generation: hp 2, alive True, record kept. Through `refine` the update does not arrive (actor_validity drops a dead or inactive actor's proposals); a later phase's write was NOT EXERCISED twice.
- The monitor's `check_entities` skips inactive or dead bodies at the top of its loop, so a law about a dead body must be a separate pass before that skip.
- H2 (level-up, hp 112 of 100) is not a heal; class B only.
Open: whether a live world reaches the state is not counted; own job R1 to R3 counts it.

## Written at close (2026-11-30, rpg-implementer-3)
- Executed on this branch (red first, mutants, affected chunks, full gate): see the ticket's Test Summary. The repro rows above held: the dead body no longer heals, the bare `hp_delta` row no longer reads it alive, and a same-tick combat update lands alone with no passive heal beside it (the passive branch reads the stored `combat.alive` of the prior state; the update's combat part merges afterwards).
- New finding from the designer's review (5d9495bf, L1): an OLD_AGE death records the death and deactivates the body but never writes `combat.alive`, so the law excludes OLD_AGE; filed as TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE (post-M1).
- Not shown: the own-job counts R1 to R3 on three worlds (its own S9, joint with lane A's Z1 to Z3, kit 1ecff819).
