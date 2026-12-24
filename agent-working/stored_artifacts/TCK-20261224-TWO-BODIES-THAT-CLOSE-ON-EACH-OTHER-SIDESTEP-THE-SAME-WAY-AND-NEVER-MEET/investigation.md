---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET
artifact_type: investigation
tags: [combat]
---

# Investigation: why two closing bodies never meet

Evidence labels: executed unless marked. Host outputs (not tracked): `rpg-measure/goal-sweep/out_sidestep1`, `out_sidestep2`, `out_sidestep_diag1`.

- q410/q411 (c25326c88, frontier_living_world s123, 66 ticks, events equal to the recorded run 1554/1554): body 5 (INTERCEPT, then PURSUE, on 14) is the only claimant of the middle tile in the recorded ticks t39-t63; 47 of 55 recorded move calls of 13 and 14 are refused by that claim. Each then sidesteps to y + 1.
- Why y + 1 (inspected): 13 has no hostile beside either side tile, so the listed-first tie decides; for 14 the sort counts hostiles at tick-start positions, and 5 touches (36, y - 1) only. A tie-break change alone would not fix it.
- q413 (two hostile bodies alone, held pursuits, 12 ticks): diagonal start dances with no refused verdict (period 6, the oscillation replan does not end it); in line, one claim refusal puts the pair on the diagonal; no blow. With freshly decided actions (no injected task) both cases closed and hit by tick 8.
- The movement rules involved were unchanged between c25326c88 and main.
