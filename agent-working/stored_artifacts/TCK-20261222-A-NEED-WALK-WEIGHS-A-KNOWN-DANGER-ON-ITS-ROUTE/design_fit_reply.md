---
artifact_type: design_fit_reply
ticket_id: TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE
status: active
layer: ai
authority: P1
audience: agent
phase: open
date: 2027-01-02
tags: []
---

# Design-fit reply: known danger and known failure lower a goal

Read at 6447ec992. Everything here comes from reading the plan, the tickets and the code. Nothing was run or measured.

## Card
- DESIGN-FIT TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE (with G, H and L)
- Identity: `DangerReport` with (kind, affected = the body itself, source).
- Lifecycle: written by `DangerReportPhase` in three cases, renewed while the case holds, ends by `danger_report_forget_ticks` or by the phase's end causes.
- Consumers: TCK-20261228-HOW-STRONG-A-CREATURE-SEEMED-IS-KEPT-ON-ITS-CARD unchanged yes (through `judge_power`); TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR unchanged yes (they change strength, which `judge_power` reads).
- Coupling: none found in the record or in `danger_cost`. The report kind is the one risk (blocker 1).
- Accepted coupling: none.
- Seams: only `danger_cost` has a signature. The report reader, the closed-place helper, the share of health lost (step 5) and the way-walker shared with the land price are not listed.
- Principles: P2, P3, P5, P6 and P7 met. P8 met once the events are built. P3/P4 would break if step 4 were kept to hunts by a test on hunger.
- Verdict: **NOT REVIEWABLE: no seam list.** Planner: add each added function or seam called from outside its module, with its signature, and rerun.
- Reason: the card allows no verdict without that list. The design itself has been read in full below. With the list and the four blockers settled I expect FIT, or OWNER_DECISION if no ruling covers blocker 3.

## Blockers
1. **A self-report makes the body fight the foe.** `attack_victims_by` (src/core/cognition.py:335-337) filters neither kind nor victim. `on_own_side(me, me)` is always true (src/engine/side_defence.py:33-38). So a report with the body itself as victim makes `struck_my_side` true, and `attacked_my_side` too when either side is wild. `src/engine/hostility.py:74, 84, 105, 136` and `src/engine/decision/strike_candidates.py:36` then read a reason to fight that lasts as long as the report. In case 3 the foe never struck anybody. Step 2 says "only feeds the price", but this reader is not named. Use a new `DangerKind` value (the enum's own text at cognition.py:176 asks for that) and let `attack_victims_by` read ATTACK only.
2. **A place beside a foe is free.** See question 3.
3. **Step 4 narrows a recorded owner ruling.** Divergence 2.220 Amendment 4 (docs/guidelines/intentional_divergences.md:3908; owner #715 7130979190) says that another body at the place is waiting, not failure. The plan names neither the amendment nor the id of a ruling that changes it. Write it as an amendment and cite the ruling id. If rpg-designer's yes of 2027-01-02 does not cover it, it is an owner decision.
4. **Two tickets still ask for what the plan drops.** G scope 6 and 7 and one acceptance criterion: after 4 give-ups across projects the place stays closed for the window even when the body moves away. H scope 1: "by the count that already ends a chase; no second count". N also has criteria the plan does not meet: both starving xfails pass, and the equal route away from the foe is taken. Amend the tickets with the ruling id, or build them. Otherwise they cannot close.

## 1. Is a shared system's job done a second time?
No, for the plan as a whole. It extends the land price, the reports, the give-up memory and the cell search, and it removes curiosity's own fear. No layer is built for an unplanned use. Three places where a copy could slip in; forbid them in the plan:
- The way. `_seen_steps` (src/engine/land_cost.py:40-50) stops at 10 tiles per axis. "The same way, but to its end" must be one helper with a bound, not a second walker.
- The closed-place test. It needs the cause of the record, which the hit of `destination_suppressed` does not carry. Extend that function; do not loop over the records again.
- The seeded direction. `wander_destination` (src/engine/tactical_destinations.py:89-103) already has the pattern.

Danger is already counted elsewhere, which is a second discount and not a second system. Curiosity (src/ai/goals/curiosity_scorer.py:189), adventure (adventure_scorer.py:277) and recover (scorers.py:388) bid 0 under a present threat, and a need loses its escalation while one acts (scorers.py:129-143). Name these in the plan, so that nobody later reads the double effect as a fault.

## 2. How the report phase learns that a goal was lost
The phase runs at src/engine/pipeline.py:292 and the strategic pass at :364. So the loss of this tick is not visible to the phase, and nothing typed says "lost because of danger". A project's `ended_by` does not say it either, and a goal that never won has no project.

Cleanest: a pure recomputation that does not ask about the loss at all. For each body the phase takes the current project's target in the tick-start state and recomputes the danger price of the way to it, over the foes perceived now. Where a foe counts, it writes or renews the self-report. The report then exists before the goal is lost, and a later loss needs no detection.
- No new field, no phase moved, no random draw, replay-safe.
- `danger_cost` reads the reports, so importing it there would make a circle. Pass the pricing function in at pipeline.py:292, as :290 does for the engagement phase.
- The early exit at src/engine/danger_reports.py:106 (no attack and no held report) must let these bodies through. Skip bodies with no perceived foe first, for cost.
- Two consequences to write down. A goal that goes on in spite of the price also leaves a report: that is right, the body did meet that danger. A goal that never won because the foe was in view leaves none: accept and state it, or proof 2 (sets out at most twice) may miss.
- The report is renewed in every tick in which the foe counts. Write only on the strategic cadence or on a change of place, or the state moves every tick.

Rejected: reading last tick's ended project (misses suspended and replaced ones), a "lost to danger" field on the project (a new durable field for one reader), the goal-choice trace (observability only), moving the phase.

The other readers of a self-report, beside blocker 1:
- `_acted_on` (danger_reports.py:164-171) picks the newest report that names the fought body. That would be the self-report, and the real one could be dropped. The plan has this row.
- `reported_dangers` :329 and `reported_ally_attackers` :356 count the holder as its own side. Skip the new kind.
- `has_danger_report_from` (cognition.py:331) wakes the brain. Skip the new kind.
- `_end_cause` :200 with `_hostile_source_in_view` :205-211. A foe that is a threat but on no hostile list does not count as in view, so a self-report ends at once when the body is at its place. Ask for the perceived threat here.
- `_merge` :262-275. Four reports at most, the oldest goes. Self-reports renewed often push out the unanswered cries for help, which changes town defence (proof 4). Evict self-reports first.
- Hunters. The report of prey that struck back stays after the prey is out of sight, and `huntable_prey` covers perceived bodies only. The price must also leave out a source the body would hunt.

## 3. "Nearer than the body stands now"
Sound for the way: a walk past or toward the foe gets nearer and pays, a walk off does not.

Not sound for the place. A body 3 tiles from a foe, whose bed, plant or hall is also 3 tiles from it, pays 0 and stays there; so does a body that rests where it stands. The stay is the dangerous part. **Let the place count when it is within 5 tiles and not farther from the foe than the body is now (`<=`), and the way when it is strictly nearer.** Leaving stays free.

Flicker: the price is a step, 0 or up to 80. One tile of movement by a foe at the 5-tile line can turn a goal, and the margin of 9 does not hold 40 or 80 points. Only the 10-tick lock slows it. After a loss the report keeps the price, so a body does not turn back at once; that damps the worst case. Measure it: goal changes per body in a scene with a foe that walks up and down at the 5-tile line, and name the limit that would call for a slope instead of a step. Do not build the slope now.

One cap of 80 for land and danger fits the land law, and so does one place for both. Three conditions:
- The floor must act on the value before the modifiers, because the winner floor reads `floor_utility` (src/ai/goals/base.py:71; src/systems/strategic_systems/intelligence.py:1255). `price_land` is that place. Read the 20 from `TIER5_WINNER_UTILITY_FLOOR`.
- "Never below 20" must not lift a need whose own bid is lower: use min(bid, 20).
- For land this changes the law of 2.371 ("a pressing need's addition is cut last", ch04 "The Price Of Land"). Say so in 2.386 and in ch04. At 20 it ties with `leave_land`, which stands last, so the need wins the tie: a body past the line does not leave bad land for that reason. Proof 8 must cover this.

## 4. The quarry on its own tile
Right idea, and healthy hunts are safe. An adjacent hunter has arrived, and "arrived" is tested first (src/engine/movement.py:243-251), so a fight at hand files nothing. A moving quarry restarts the count (:79-92). What changes is a quarry that stands still out of reach, which is the case meant.

Cleanest form: leave the quarry out of `_place_occupied` (:107-109) and let the normal causes follow. No new cause. Required:
- That function looks at the ring of one tile as well as the target tile. With the quarry's companion beside it the record stays OCCUPIED and the stand goes on. State it as a limit.
- `_step_query` (:121-126) gives no quarry when the quarry stands on the step itself. Use `sliding.quarry.body_id` directly.
- It is not only hunts. All fighting writes PURSUE and INTERCEPT (src/engine/tactical.py:465-476, 522-532). A guard behind a fence now files real failures; four end its project (src/systems/strategic_systems/blocker_lifecycle.py:185-199), while the engage goal (src/ai/goals/scorers.py:263-328) does not ask the gate. It can win again and stand. Let the engage goal ask the same gate, or state the limit and prove that guards do not stand longer than on main. No test on hunger inside movement.
- The due time changes from 10 ticks to 50 or 100, and a walls-only record has no time at all (src/strategy/experience_due.py:22-33).
- The give-up marks the quarry's cell as searched (src/engine/search_cells.py:379-395), which closes the remembered game there. That is wanted; write it down.
- Ask the gate for both PURSUE and INTERCEPT. `objective_walk_purpose` only gives WANDER (src/strategy/navigation_purpose.py:81-83).

## 5. The gate in the scorers
No conflict. The latch lifts a refusal only for the stored target with the same purpose (src/strategy/destination_suppression.py:71-75), and asking is a pure read. The live score replaces the stored one (intelligence.py:1406), so a closed place loses its hold. A lock of 10 to 50 ticks still holds a new project that long; fine.
- `HarvestingScorer` returns its held score early (scorers.py:104-106). Ask the gate before that line.
- OCCUPIED does close a place for the existing askers (the rest tile, the rounds, curiosity) and will not for the new ones. State both.
- A give-up of the same tick is not visible to a scorer; it is from the next pass on.

Reopening after more than 5 tiles is the real weakness. A body that turns to another goal walks away, the place opens, and it comes back; a record with walls only has no other end. Counting it in the proof is right, but give the count a limit now: more than 2 returns in 1,000 ticks means point 6 of the ruling is built.

## 6. Where the held direction lives
In the running `leave_land` objective's own `target_position`. `_walked_to` (src/engine/rest_tile.py:124-132) already reads it, and `_target_position_moves` (src/ai/goals/live_record_route.py:205) already lets it move. Store one far tile as the target, not a leg at a time. No new field is needed.
- `_walked_or_nearest` (rest_tile.py:152-154) keeps a walked tile only when its land is harmless. The far tile needs its own rule to be kept, tested after the calm tiles and the known places, so that calm land found on the way wins.
- "Turns once" must be readable. The give-up record comes due after 50 to 100 ticks or 5 tiles, so it alone does not hold the turn; the new far tile in the objective does.
- When another goal interrupts, the paused project keeps its tile; `_step_at_candidate` (live_record_route.py:237-248) would overwrite it with a new one. Hand the held tile back instead, or state the limit.
- The draw is replay-safe as `DeterministicRNG(state.seed).get_float(domain, tick, entity.id, n)`: a pure function. Draw only when no tile is held; keyed on the tick it changes every pass until the project exists. Give it its own domain or draw number. "No random draw" in the plan's own section is then wrong; correct it.

For the search, `rank` cannot do the job. `next_search_target` (src/engine/search_cells.py:248-266) orders cells inside one tier and takes tiers in turn, so calm land in the next tier loses to harmful land in the first. Use the `usable` argument in two passes: calm cells over all tiers, then harmful ones it can afford. Also:
- `land_cost` returns points capped at 80 and sees 10 tiles. "Less health than it has" needs the health lost as its own function, used by both.
- `_harmless` (rest_tile.py:57-65) reads the region as it truly is. Say how an unseen cell counts; ch04 already accepts this reading for remembered places.
- Remembered game and settlements are taken before cells (src/ai/goals/opening_steps.py:336-345) and are not tested for land. The exploring walk (src/engine/ground_walk.py:54) uses the same search. Include or name both.

## 7. Laws and recorded divergences
- 2.220 Amendment 4: blocker 3.
- 2.371 and ch04 "The Price Of Land": the floor changes it. Its limits also say that two places of one goal are not compared by their land; step 5 changes that for search cells.
- ch04 on curiosity's fear of reported places (near line 2030) and the divergence that records it: replaced. Amend both, do not leave two laws.
- 2.383 and ch04 "Hunting", last limit line: goes.
- ch04 "Leaving Land That Harms": "with no harmless tile or place known there is no goal" goes.
- AGENCY-07: no break. The price makes no flight. Keep it so: a self-report must not feed the flight gate.
- KNOW-05 and PERC-02: met if a report's source that is not perceived is judged by belief (`judge_power` does this) and placed where last seen, never at its true position.
- docs/engine: no change while the phase keeps its place. 2.386 does not appear in docs at this commit; 2.384 and 2.385 do not either.

## 8. One delivery or two
One piece is acceptable: one sentence, one price function, one gate. But build and measure it in two stages on the one branch: first G, H and L (own failures, bad land), then N (danger price and memory). N moves every errand of every body; the others move stuck bodies only. Mixed, the three-world comparison cannot say which one cost the errands. If N misses its proofs, the first stage ships alone.

## Required changes, short
1. Seam list with signatures; rerun.
2. New `DangerKind` for the body's own report; every reader above named with skip or read.
3. Place counts at "not farther", way at "nearer"; foe-at-the-line scene with a count.
4. The third case as the recomputation in question 2, injected at pipeline.py:292.
5. 2.220 amendment with the ruling id; quarry left out of `_place_occupied`; the engage goal's answer.
6. Tickets G, H and N amended with the ruling ids.
7. Two-pass `usable`, health lost as its own function, far tile in the objective, the draw declared.
8. Floor as min(bid, 20) before the modifiers, 2.371 amended.
9. A limit for returns to a reopened place.
10. Two stages.

## Second reading, 2027-01-02

Read at cc4f399aa: the revised plan, the three changed tickets, `land_cost.py`, `land_price.py` and `destination_suppression.py`. Read only, nothing run.

### Verdicts
- Stage one without step 4 point 1 (G, L and H point 4): **FIT**, with changes 1 to 4 below made in plan.md before code.
- Whole plan: **OWNER_DECISION**, for step 4 point 1 only (2.220 Amendment 4, owner #715 7130979190). With his yes, and changes 5 to 7, it is FIT.

### The first blockers
1. Self-report as a reason to fight: settled (new `DangerKind`, `attack_victims_by` reads ATTACK only, proof 11).
2. A place beside a foe: settled (step 1, "not farther").
3. The owner ruling: open, correctly held back.
4. Tickets against plan: settled for G scope 6 and 7, H scope 1 and the xfails. N criterion 3 was rewritten into something the plan does not build (change 5). The ticket notes cite rpg-designer by date only; add the path or message id of the ruling.

### The seam list
Present, and no name holds a kind or a use. Corrections are in changes 1, 2 and 6.

### New or left over
Stage one:
1. `health_lost_on_way(entity, state, target, stay)` has no length. `land_cost` must keep its 10-tile sight (src/engine/land_cost.py:48) or its result changes, but step 5 needs the whole way there and back, or wide bad land is counted too cheap. Add the limit as a parameter; `straight_way.tiles` already has one.
2. The test "this ground does not harm this body" will be asked by the cell search, the opening steps and the explore walk, but today it is private (`_harmless`, src/engine/rest_tile.py:57). Name it as a seam, one function, or it will be written twice.
3. Step 4 points 2 and 3 do nothing without point 1. A quarry on the target tile always makes the record OCCUPIED (src/engine/movement.py:107), and `given_up` leaves OCCUPIED out. Build 2 and 3 together with 1. Until then proof 5 cannot pass and ticket H stays open: stage one can close G and L, not H.
4. G point 8 and its criterion "Goals aimed at a creature do not change" contradict step 4 points 2 and 3 once those are built. Write the exception into ticket G, or move that criterion to "until ticket H".

Stage two:
5. N criterion 3 now reads: of two places for one goal, the one without a known danger on its way is taken. No step does this. `price_land` prices the one target its scorer has already chosen, the nearest (src/ai/goals/land_price.py:29-48), and ch04 states that two places are not compared. Either drop the criterion, or add a step, a seam and a proof. I suggest to drop it: it belongs to the way round a danger.
6. `PricedDanger` must say whether the foe is perceived now. The report phase may count perceived foes only; if a remembered one counts, a report renews itself for ever. The phase also needs `danger_on_way`, not only `priced_dangers`, so what is passed in must do both. Step 1 still calls the function `danger_cost(entity, state, target)`; use the name and signature of the list.
7. Step 2 writes "on the strategic cadence or when the foe's place changed". A walking foe changes place at every step, so this writes nearly every tick. Keep the cadence alone.

### Build as a check, not a change
`given_up` takes its answer from `_experience_hit`, latch included, with the cause as a filter there (src/strategy/destination_suppression.py:78-90). A pending record carries its cause too: leave OCCUPIED out of `_record_hit` in the same way.
