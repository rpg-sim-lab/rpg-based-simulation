---
status: active
layer: engine
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES
phase: inprogress
date: 2027-01-01
tags: [combat]
---

# Plan: a chase works

One plan for five tickets: T1 TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES, T2 TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED, T3 TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND, T4 TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS, T5 TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED.

**Where the section "Changes after the design read" differs from the text above it, the changes hold.**

**In play:** a hunter that catches up strikes, gives up only when it really loses ground, and goes to what it killed.
Tree read: swing, 7fefc6212f. Nothing was run. [R] = read in code, [G] = guess. 

## What happens today

**T1 lost tick: exists [R].** A held chase is dispatched as movement, not to the brain (`scheduler._critical_item`). When the quarry is in reach, `executor._entity_move_updates` and `worker_logic.default_simulation_worker` only end the move (`move_ends_here`, `tracked_move_completion_update`). That is tick 29. `_has_idle_strike` wakes the brain at 30, when the quarry has left.
A finished *flight* leg already avoids this: `candidate_selector.flight_leg_done` wakes the brain at once, and `end_finished_flight_leg` (called in `domain/cognition.py`) ends the move if the brain gives no new task.

**T2 does not go to its kill: exists, cause open.** A carcass is learned only on its own tile or by the senses every 5 ticks, inside a 10-tile box (`known_places.perceive_places`) [R]. By the formula (Manhattan distance, before the attribute bonus): a spider smells one to about 11 tiles, so ten tiles is the edge; a wolf to the box edge; a human never notices one before touching it [R]. Then `opening_steps._scavenge_step` takes the nearest known carcass within 20 tiles. Its home range test does not apply here: no world data sets `leash_radius` [R]. Likely "not noticed" [G]; "noticed, not chosen" is not excluded.

**T3 stalemate counter: exists, smaller than written [R].** `tactical.py` ~384-404: every decision of a plain pursuit adds 1, a tile seen before adds 5, and above 10 the chase breaks off, also when it gains. Intercept, bracketing and kiting carry no counter, so there it falls to 0. GONE: the extra +1 when a move was re-issued.

**T4 follow-ups [R].**
- Item 3, the approach memory lives on under kiting: exists. Only its re-issue part is gone.
- Item 4, the ranged wake counts the own tile and ignores line of sight: exists, costs only a brain turn.
- Item 5, settings loading (optional file, cache, path from the working folder): exists, in many settings files.

**T5 stale stored target: exists, much narrower [R].** Both dispatchers refresh the target each tick the move is scheduled. It goes stale only when it is not: readiness bar not full (so after each blow), or reduced level of detail. `food_observation.py` only observes.

## Smallest shared core

One rule: **a chase that has arrived is the brain's business in that same tick.** New `chase_arrived(entity, state)` beside `flight_leg_done`: a held tracked move is complete, and the chaser or the quarry stepped on the previous tick. Used twice: as a wake in `scheduler._is_free_body_woken`, and in `end_finished_flight_leg`, renamed for any finished move. The brain decides at tick 29. Actions are routed before movement, so the swing starts while the quarry is beside it. No blow starts by itself. The "just stepped" limit stops a brain turn every tick when reach is there but sight is not. The dispatchers stay as fallback.

**No new durable field in any ticket**, so none forces a design review. One is still worth asking for T2 (a second way to learn a place).

## Order and change

**1. T1.** `candidate_selector.py`, `scheduler.py`, `domain/cognition.py`. No data row. The ticket asks to end the chase in the movement step; this is another way to the same result, so adjust its Scope 1. Law: ch02 l.355-358, kernel.md Sticky-Task Law, tactical_contract "Wakes of a fight". Divergence **2.361**.

**2. T4 item 3, then T3.** `core/approach_memory.py`: a new task payload that does not write the memory drops it. A re-aim writes no payload, so it keeps it. Then one helper in `tactical_approach.py`: nearer to the same quarry than at the last decision = counter 0, else +1; pursuit, intercept and bracketing all carry it. The "same tile" +5 stays. The 10 and 5 move, unchanged, to `data/content/movement/pursuit_settings.yaml` (`content/pursuit_settings.py`, `content/schema.py`). Law: tactical_contract section 5, ch04 l.70, parity COMB-010, 274, 275. Divergence **2.362** (amends 2.270).

**3. T2.** First step: trace the spider scene with real swings: is `carcass:<id>` in its known places, and which step does it choose? If not noticed: in `known_places._known_places_write`, a body whose own blow killed learns that carcass as an ordinary `KnownPlace` on the next tick, read from the corpse and the dead body's death record. The usual life applies (limit of 8, dropped when seen gone). It feels its own blow land, so it reads nothing hidden. Hunger and diet still decide whether it goes. If noticed but not chosen: STOP, back to the planner. Law: ch04 "Known places", ch03 3.2. Divergence **2.363**.

**4. T5.** Let the readiness gate in `_critical_item` pass held tracked moves, so target and end of chase stay current; walking has its own clock. Own commit, easy to drop. Level of detail stays a limit, written in `known_limitations.md`. Divergence **2.364**.

## Dropped

- T4 item 4: no wrong act, and the strike branch changes reach. Keep as a small ticket.
- T4 item 5: content loading, not a chase. Own ticket.
- T3 and T5 world measurements: one scene each instead.
- The chase timeout `should_give_up_chase` (15 ticks): dead code, nothing raises `chase_ticks`. Do not revive; note it.

## Scenes (real kernel, two kinds, result at the end, control)

| Ticket | Scene | Kinds | Control |
|---|---|---|---|
| T1 | hunter behind a walker: a swing begins in the tick after arrival; more blows land than in the control | wolf, spider; walkers person, orc | new wake off |
| T3 | a slow but gaining chase is never broken off and ends in a blow | wolf, goblin | quarry equally fast: breaks off at the same limit |
| T2 | prey dies some tiles off: the hunter walks there and eats | wolf, spider | a fed hunter does not go |
| T5 | quarry turns while the chaser's bar fills: stored target = its tile each tick | wolf, orc | gate back on |

T1 extends `test_a_blow_lands_at_the_end_of_its_swing_through_kernel.py`. T2 removes `one_tick_swings` from `test_a_territorial_body_moves_its_home.py`.

**Likely to break [G]:**
- T1: `test_pursuit_completion`, `test_flight_leg_done_wakes_the_brain`, `test_closing_bodies_meet`, `test_diagonal_melee_pair_strikes`, `test_a_hunter_whose_quarry_walks_off_goes_on`, `test_a_badly_hurt_quarry_is_run_down`, `test_leaving_a_fight_is_an_ordinary_step`.
- T3/T4: `test_held_pursuit_redecided`, `test_anti_stalemate`, `test_pursuit_settings`, `test_conflict04_*`, `tuning_literal_*.yaml`.
- T2: known-places and scavenge tests.
- T5: `test_pursuit_target_refresh`, `test_executor_context_parity`, `test_haste_life`.
- All: run fixtures and pins.

## Other deliveries on the same lines

Strike branch (`creature-strikes`) against us:
- **Same file:** `content/schema.py`, different classes; easy merge.
- **Not touched there (committed diff):** scheduler, candidate_selector, tactical, known_places.
- **Same meaning:** its reach and swing pace change who is "in reach" and how many blows land, so T1 blow counts move. Assert order and "more than the control", never exact numbers.
- **Divergence numbers:** it has none from 2.361 yet but will need some. Reserve ours now, or number at merge.
- Best: start after the swing PR merges; whoever lands second restages fixtures.

Also near: A-PURSUING-HOSTILE-WAKES-ITS-TARGET and A-HUNTER-BESIDE-ITS-PREY-DOES-NOT-WAKE-IT. Do not run them at the same time.

## Worker runs (each under 90 minutes)

1. T1: code, scene, law, 2.361.
2. T4 item 3 + T3: code, data rows, scene, 2.362.
3. T2: trace first, then code, scene, 2.363.
4. T5: code, scene, limit text, 2.364.
5. Broken tests, parity rows, fixtures, close tickets, file the splits.

Runs 1 to 4 each fix the unit tests they break.

## Changes after the design read (FIT_WITH_NOTES, all notes taken)

1. **Order: T4 item 3 and T3 first, then T1, then T2.** T1 adds decisions, which the old counter would punish. Divergences: T3 2.361, T1 2.362, T2 2.363.
2. **T3 measures a new nearest distance, not "nearer than last time".** `ApproachMemory` gets two typed fields: `nearest` (the smallest distance to this quarry so far) and `no_gain` (decisions since then). A new nearest sets `no_gain` to 0, any other closing decision adds 1. They are keyed by the quarry, so a new quarry starts at 0, and they end with the memory: a wait, a blow, another task. `stale_ticks` leaves the payload of pursuit, intercept and bracketing. This is a durable change: it is in the hashed form and in a saved game; the proof digest gets its next version.
3. **Going back and forth** adds 5 only when the body has stepped since its last decision and stands on a tile of its last four; a body that has not stepped yet is not going back and forth. A new nearest clears this too. A decision taken in reach counts nothing.
4. The count is of decisions, not ticks: every extra wake spends it faster. The law text says so.
5. **T1 wakes on the change "was not in reach before the last step, is in reach now"**, read from the last position and the tick of the last move of both, as `just_left_swing_reach` does; no stored state. Only for pursuit, intercept and bracketing, only for a living quarry that the chaser perceives, with `in_swing_reach` as the one reach test. `end_finished_flight_leg` then ends a finished flight leg or an arrived chase, nothing else.
6. **T2: the killer learns from its own landed blow.** The landing of a swing that kills is what the striker itself felt, so the place where that blow landed is a place it knows; it is not read from the record of a death. Prey that dies later of a wound or of hunger out of sight teaches nobody anything. The step starts with a trace (cause and tick of the death, distance of the killer, whether the carcass is among its known places, which step it takes); if the death was not the blow's, or the carcass is known and not chosen: stop and ask.
7. **T5: nothing is changed in the code.** Movement follows the living quarry itself and the wake of T1 passes the readiness gate. The limit is written down: the stored target of a held chase can be some ticks old while the bar fills. Its second acceptance point (a chase across ticks with no brain turn) is the scene of T1.
8. T4 item 4 and item 5 become a ticket of their own at the close.
9. Scenes in addition: T1, a ranged hunter with its sight blocked and a walking quarry, brain turns counted; T3, back and forth at a constant distance is broken off, a slow walker that has not stepped is not, a new quarry starts at 0; T2, prey that bleeds out unseen is not learned.

## Durable state, lifecycle and clocks

`ApproachMemory.nearest` and `ApproachMemory.no_gain` on the task of a body. Written by the tactical pass with every closing move, kept while the task is a move toward the same quarry, dropped with any other task. No clock. In the hashed form and the saved game; an older save without them loads with `nearest` = the remembered distance and `no_gain` = 0.

## Revert

Each ticket is one commit; T2 and T3 can be taken back alone.
