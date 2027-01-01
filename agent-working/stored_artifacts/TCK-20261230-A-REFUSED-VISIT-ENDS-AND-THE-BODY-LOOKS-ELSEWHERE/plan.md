---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
date: 2027-01-01
tags: []
---

# Plan: a creature leaves a place that cannot help it and goes to another one

Read on main 286331061. Design: `docs/plans/systemic_world/refused_visit_design.md` (confirmed). One plan, one PR, one commit or more per ticket. Causes and traces: `investigation.md`.

| Ticket | In this PR |
|---|---|
| TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE | the core, steps 1 and 2, with the inn choice for a meal |
| TCK-20261214-SLEEP-AND-RECOVER-TRY-ONLY-THE-NEAREST-INN-NOT-THE-NEAREST-USABLE-ONE | solved by #1407; the two-inn test, step 3 |
| TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP | solved by #1467; its scene has two kinds and passes; only the shop choice changes, step 2 |
| TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE | not here until the owner has said yes |

## Step 1: one answer at the door (ticket 20261230)
1. New `src/engine/door_answer.py`, pure, no state kept: `door_answer(state, body, building, service)` gives one of YES, REFUSED, CANNOT_NOW, FULL, OWN_MATTER, NOT_OFFERED. It calls the predicates the services use; it copies none of them.

| Service | REFUSED | CANNOT_NOW | OWN_MATTER |
|---|---|---|---|
| SELL | `serves` is false | not working; spare goods, but the purse buys no unit or the shelves hold none | nothing to spare |
| WORK | `serves` is false | not working; the wage cannot be paid | can already pay a meal; would not finish alive or awake |
| MEAL | never: the inn meal does not ask the holder today, and whom a place serves is not this batch | not working | diet, no coin, not hungry |
| BED | as MEAL | not working | no coin |
| MEMBERSHIP | `serves` is false | not working | |

   FULL is only the bed (`finds_no_bed`). NOT_OFFERED (a shop that hires nobody) is neither an end reason nor remembered: the sign says it. A shift stopped only by a present threat is not an answer: the visit waits, as today (rule 5).
2. `building_arrival`: `_hunger_arrival` asks SELL, MEAL, WORK in today's order and does the first YES. The step to a meal in reach stays. With no YES the visit ends: COMPLETED when this visit was served (the held task is this building's act with outcome SUCCESS, the test `_bed_arrival` uses) or when only OWN_MATTER and NOT_OFFERED are left; else ABANDONED through `end_record`, `REFUSED` if one answer was REFUSED, otherwise `WAY_CLOSED`. `finished_visit` and its second question go. `_bed_arrival` asks the same function for its bed.
3. `core/cognition.RefusalPurpose`: new values for SELL, WORK and MEAL. `TRADE_OR_WORK` stays for reading only. `known_places.arrival_refusals` writes what `door_answer` says for each service asked: REFUSED, CANNOT_NOW and FULL write the tick, YES clears, OWN_MATTER and NOT_OFFERED write nothing. `_refused_at_the_door` goes. `refused_for` also reads `TRADE_OR_WORK` for SELL and for WORK, until its time is over.
   Both callers read the same tick's state, so the refusal is written in the tick in which the visit ends. The bed works this way today.
   A body without the coin for a bed no longer marks the inn (rule 3). It does not walk back: `known_bed` tests the coin first.
4. `door_answer` also runs in a brain worker: it reads only what `WorkerPacket` carries, no world index. `known_places` imports it lazily, as it does the two predicates today.

## Step 2: the choice of a place (ticket 20261230)
1. `work_shift.nearest_inn` takes a test for the candidate, used before the nearest is taken: not refused for MEAL, and inside the body's range. Its walk over `state.buildings` and its tie rule stay. `inn_in_reach` and `meal_position_after` both pass the same test, so the sum "do I reach the meal alive" is made for the inn the body walks to. The sentence that a farther inn does not stand in for a nearer one goes, also in the Bible if it says so.
2. `known_shop_that_buys` and `known_work_place` read SELL and WORK.
3. `opening_steps._nearest_known_settlement_place` (rule 8) leaves out a building refused for SELL, WORK or MEAL inside the recheck time, and one whose shown services cannot help the body as it is now: for SELL it has something to spare, for a meal `admits(EAT)`, for work it may take a shift. A building with no service seen yet stays.
4. `gear_offer.known_gear_shop` judges the holder as last seen, as the sale choice does, not the present one. At the shop the purchase keeps asking `serves`, so a refused errand still ends REFUSED and rests the shop. Only the shop choice: `better_gear` and the worth of a weapon are not touched.
5. Event `visit_ended_unserved`, on the change only, in `observability/extraction/strategy.py`: body, place, need, `ended_by`, and the services refused that tick, read from the ended record and the new refusals. Nothing new is stored. The page says "in the existing rejection record"; that one is a counter by reason and cannot name a place, so the event replaces it. It adds nothing to `latest_intent_results`, so the limit that ends a goal after repeated rejections does not see it.

## Step 3: scenes, the other tickets, docs
Scenes and rows: `test_plan.md`. Docs: ch04 (needs and visits; the inn sentence), the design page, divergences 2.354 (the end of a visit), 2.355 (one refusal per service), 2.356 (the inn for a meal), 2.357 (the search's first step), parity rows, event catalogue.

## Files
`src/engine/`: door_answer (new), building_arrival, known_places, work_shift, gear_offer (`known_gear_shop` only), building_services or service_admission only if a predicate must be split for its reason. `src/core/cognition.py` (enum values). `src/ai/goals/`: opening_steps, ways (only if the signature moves). `src/observability/extraction/strategy.py` and the event registration. Tests, docs, allowlists that name the moved functions.

**Not touched** (other work is running there): engine movement, legality, interruption, action_wake, tactical, combat, swing, patches, checkpoint, checkpoint_fields, evolution; pipeline phases actions, body_actions, movement, interactions; core busy, state, updates; species, skill and action rows; generated worlds. If a step needs one, the worker stops and the planner asks rpg-planner.

## Limits
No new saved field, no state-hash version, no random draw, no kind or faction named, no new number. Saved contents differ, so a world pin may move. It is re-recorded only after the first differing tick is shown to be such a refusal, each named in the ticket and the PR.

## Revert
Revert the PR. A save written meanwhile holds refusal values the old code does not know; worlds are remade, not carried back.

## Runs
Three worker runs, one per step, one at a time, each ending with a hand-on note. Main is merged in before each; birth talent is expected meanwhile. Steps 1 and 2 are not merged alone: after step 1 a refused body leaves, and only step 2 stops its search leading back.
