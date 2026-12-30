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
Running becomes a real choice, weighed at every tile: the same clock with one more factor, paid in stamina. Tiredness gets one meaning, "out of breath", a second row of the body states that exist already. It replaces the 30% weaker blow. Builds on the walking clock (4b).

## Decisions
1. **Haste, not a stored gait.** The decision writes how much the walk is worth: `haste`, one number on the navigation component, 0 for every ordinary walk. Whether a tile is walked or run is worked out at that tile from haste, breath and ground (decision 8), so no stored "run" can outlive the breath for it, and the body weighs again at every tile although it decides only every ten ticks. The movement mode still says what a step is for.
   Life of `haste`, by the pattern of `purpose_and_gate_after`: a new target takes the update's haste, or 0 when it names none; a mode set without one means 0; a cleared target means 0; re-affirming the held target keeps the stored one; step, yield and failure updates leave it alone. `NavigationUpdate.merge` follows the same rule. `route_movement_intent` reads the pending value first, then the stored one, as it does for the mode.
2. **Time.** `Gait` (WALK, RUN) is a typed value in core that lives for one step. `step_ticks` takes it: `max(ground x kind x gait, 1.0) x load x wounds`; run factor 0.8. At most one tile a tick, as before. One function gives a gait's time factor and its price together, for the step, the swap and later the careful step and the charge.
3. **Price.** Walking 1 stamina a tile (3 today; the designer changed 2 to 1 on 2026-12-30). Walking never tires a body; running does, and a weak body gets its breath back at half speed: no body takes more than one tile a tick, and one weak from hunger or lost sleep still wins back 1 a tick. Running 6. Both in the movement settings; `StaminaComponent.MOVE_COST` goes. The two bodies of a swap each take the time and the price of a walking step. A body pushed aside pays nothing, as today. The refusal of 4b gives back what the step stated.
4. **Kinds.** A species row may override `run_factor`; the wolf says 1.0: its trot is no faster, so it never runs and pays only the walk. No kind name in code.
5. **Out of breath** is a row in the body states file: measure `stamina_points` (points, not a share, or more endurance would move the line), worse below, enter 10, leave 30, pace 1.4, and a new optional field `bars_skills: true`. Start and end, digest, checkpoint and the entered/left event come with the mechanism. The two legality checks and the offer of a skill ask `skills_barred(entity)`, which reads the held states' rows.
   A body out of breath cannot run: `may_run` = not out of breath and stamina for one more running tile.
   For results by kind the body row of the review record says how often a body was out of breath and for how long, from the entered and left events. The vitals report reads the held state from the body, not a threshold of its own, and does not import the engine.
6. **One punishment.** `exhaustion_penalty` and `exhaustion_threshold` and the 0.7 in the attack go in the same change, with the trace line. The old fields leave the saved component by the rule the memory clean-up brings for removed fields.
7. **Endurance has its use.** Largest stamina = 100 + 5 x max(0, endurance - 5), its three numbers in data, in the one place that derives stats; it replaces the unused `derive_max_stamina`. Current stamina is cut to a smaller maximum and not raised with a larger one, except at a level, which refills stamina as today: the new maximum is set first. A body that is compiled, spawned, born or rebuilt gets the right maximum and starts full. Endurance rises by a fixed 2 a level already, so this works from the first level-up. It stays closed to placed points (own ticket).
8. **When to run is weighed, not switched.** One pure function `choose_gait(haste, gain, breath)`, numbers only, asked at each step:
   run when `haste x gain > breath_weight x (1 - share after this tile)` and `may_run`.
   - `haste` = the bid of the winning proposal without its head start: the flight's, or the strike's in a chase.
   - `gain` = 1 - own running ticks / own walking ticks, both from `step_ticks` with the ground of this tile: 0.2 for a person on plain ground, 0 on a road, where walking already takes the least a step can take, and 0 for a wolf.
   - First `breath_weight` 15, in the movement settings: at danger 60 a body runs down to a fifth of its breath, at 40 to about half. A frightened body spends more than a hunter: who runs out follows from what is at stake.
   The decision writes a haste above 0 in two cases only:
   - a flight that won as FLEE, all of which go through `flight_from`;
   - a chase after a strike won, by PURSUIT or by INTERCEPT (the usual case for a moving quarry), when the quarry moved lately and is not closing in, as the danger reading sees it; its destination is not read.
   Everything else says 0 and walks: KEEP_AWAY, bracketing, kiting and its blocked case, cover, guard, regroup, leash returns, and the hunger walk to prey before a strike has won.
   **The old mode factors go** (pursue 1.2, retreat 1.5, wander 0.5): they feed only the readiness a body needs before its next step, and would be a second speed beside this one. The weather's factor stays. Effect: at most a tick after a blow; disclosed.
9. **Stamina joins the state digest.** It decides steps and skills and is missing there today. The kept fields of the component go in, and `haste` when it is not 0; the GAP rows go. The lead agreed on 2026-12-29: the next free version number at merge, no other change of the saved form in the PR, and the PR body says why the hash moves. **This change therefore lands after the memory clean-up**, which brings the rule for removed fields.
10. **Weak estimates.** Readers of "tired" that use 10 or 20 points of their own (attribution, work queue) read the state instead where they mean the same thing; the shares used by rest and resolve stay.

## Steps
Run 1: 5, 6, 7 (state, penalty, largest stamina) with units. Run 2: 1 to 4, 8 and 9 with units. Run 3: the review-record row, both scenes, docs (Bible 01 with the stamina formula), divergence 2.337.

Decision 7, as built: the formula lives in `src/content/progression_settings.largest_stamina` (the world builders may not import `progression`); a body being made takes it from its own endurance, a recompute and a rebuilt survivor from the endurance it acts with.

Run 3, as built: the review record's `body` row is written once per body, so the breath is a per-body field (`out_of_breath`) of its key and tick rows, and counts and lengths are read from its changes.

## Scope guards
No charge, guard, bow, careful step. No new goal and no change to who starts or gives up a chase: the chase ends because a hunter falls behind and the comparison picks something else, or its target is caught.

## Vision and consumers
Careful step, charge and guard each state a price where running does. A weapon or trait can later touch the two species numbers. Whoever reads "out of breath" (graze, the fighting style) asks the state by name.

## Known limits
- A kind that walks a tile a tick gains nothing by running: wolf, dragonkin. The small plant eater therefore walks slower than a wolf, 1.25 ticks a tile (designer, 2026-12-29; row of 4b).
- `should_give_up_chase` has a time limit nobody counts for; found, not repaired here.

## Risks
A badly hurt body out of breath is no slower than before, since the slowest pace counts; it loses only running and skills. The state rows are now looked at nearly every tick for a body below full stamina. Flights succeed more often at first and end in a caught body more often late. Skills are lost for a while after a long run. Disclosed, not tuned.

## Revert path
Revert the PR; the rows and code go together. A save made with it needs the loader's rule for `haste`.

## Design review
FIT_WITH_NOTES, 2026-12-29. All seven must-changes are taken in; the second and third by storing haste in place of a gait. Sentence for the PR: "Running is the same walking clock with one more factor and a price in breath, and being out of breath is one more row of the body states; the code names no kind, goal or role."
