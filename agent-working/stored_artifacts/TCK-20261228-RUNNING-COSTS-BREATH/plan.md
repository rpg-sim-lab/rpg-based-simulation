---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-RUNNING-COSTS-BREATH
artifact_type: plan
date: 2026-12-29
tags: []
---

# Implementation Plan

## Summary
Running becomes a real choice: the same clock with one more factor, paid in stamina. Tiredness gets one meaning, "out of breath", a second row of the body states that exist already. It replaces the 30% weaker blow. Builds on the walking clock (4b).

## Decisions
1. **Gait.** `Gait` = WALK or RUN, a typed field on the navigation component beside the movement mode. The mode says what a step is for, the gait how it is taken; a chase lasts longer than one decision, so it is stored. Any movement update that names no gait means WALK, so a run never outlives its reason.
2. **Time.** `step_ticks` takes the gait: `max(ground x kind x gait, 1.0) x load x wounds`; run factor 0.8. At most one tile a tick, as before.
3. **Price.** Walking 2 stamina a tile (3 today): what an ordinary walk wins back at 2 a tick, so a walk never tires a healthy body; one weak from hunger or lack of sleep wins back half and does tire. Running 6. Both in the movement settings. A swap costs what a walking step costs. The careful step (4a) later states its own price in the same place. The refusal of 4b gives back what the step stated.
4. **Kinds.** A species row may override `run_factor` and `run_stamina`; the wolf says 1.0 and 2: its trot is no faster and costs no breath. No kind name in code.
5. **Out of breath** is a row in the body states file: measure `stamina_points` (points, not a share, or more endurance would move the line), worse below, enter 10, leave 30, pace 1.4, and a new optional field `bars_skills: true`. Start and end, digest, checkpoint and the entered/left event come with the mechanism. The two legality checks and the offer of a skill ask `skills_barred(entity)`, which reads the held states' rows.
   A body out of breath cannot run: `may_run` = not out of breath and stamina for one more running tile.
6. **One punishment.** `exhaustion_penalty` and `exhaustion_threshold` and the 0.7 in the attack go in the same change, with the trace line. The old fields leave the saved component by the rule the memory clean-up brings for removed fields.
7. **Endurance has its use.** Largest stamina = 100 + 5 x max(0, endurance - 5), in the one place that derives stats; it replaces the unused `derive_max_stamina`. Current stamina is cut to a smaller maximum and never raised to a larger one. Endurance rises by a fixed 2 a level already, so this works from the first level-up. It stays closed to placed points (own ticket).
8. **When to run is weighed, not switched.** One pure function `choose_gait(value, gain, breath)` beside the decision comparison:
   run when `value x gain > breath_weight x (1 - share after the next tile)`.
   - `value` = what the winning proposal is worth: the flight's bid, or the strike's bid in a chase.
   - `gain` = 1 - own running ticks / own walking ticks, both from `step_ticks` with the ground of the next tile: 0.2 for a person on plain ground, 0 on a road, where walking already takes the least a step can take, and 0 for a wolf, which so never runs.
   - First `breath_weight` 15: at danger 60 a body runs down to a fifth of its breath, at 40 to about half. A frightened body spends more than a hunter: who runs out follows from what is at stake.
   Asked where the brain has already decided on a pursuit or a flight, and only while running can help: in a chase, the quarry is moving and is not coming to me; in a flight, the winner is FLEE, not KEEP_AWAY. Everything else walks. Groups, kiting and leash returns walk for now.
   It is asked again at every decision and also when "out of breath" begins, which ends the run on that tick.
9. **Stamina joins the state digest.** It decides steps and skills and is missing there today. All kept fields of the component and the gait go in, the GAP rows go. The state hash changes: own version, no other change of form mixed in. The lead agreed on 2026-12-29: the next free version number at merge, no other change of the saved form in the PR, and the PR body says why the hash moves.
10. **Weak estimates.** Readers of "tired" that use 10 or 20 points of their own (attribution, work queue) read the state instead where they mean the same thing; the shares used by rest and resolve stay.

## Steps
Run 1: 5, 6, 7 (state, penalty, largest stamina) with units. Run 2: 1 to 4 and 9. Run 3: 8, both scenes, docs, divergence 2.337.

## Scope guards
No charge, guard, bow, careful step. No new goal and no change to who starts or gives up a chase: the chase ends because a hunter falls behind and the comparison picks something else, or its target is caught.

## Vision and consumers
Careful step, charge and guard each state a price where running does. A weapon or trait can later touch the two species numbers. Whoever reads "out of breath" (graze, the fighting style) asks the state by name.

## Known limits
- A kind that walks a tile a tick gains nothing by running: wolf, dragonkin. The small plant eater therefore walks slower than a wolf, 1.25 ticks a tile (designer, 2026-12-29; row of 4b).
- `should_give_up_chase` has a time limit nobody counts for; found, not repaired here.

## Risks
Flights succeed more often at first and end in a caught body more often late. Skills are lost for a while after a long run. Disclosed, not tuned.

## Revert path
Revert the PR; the rows and code go together. A save made with it needs the loader's rule for the gait.
