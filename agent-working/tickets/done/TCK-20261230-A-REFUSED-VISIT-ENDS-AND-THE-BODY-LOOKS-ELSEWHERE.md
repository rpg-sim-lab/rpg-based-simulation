---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
phase: done
date: 2026-12-30
tags: []
---

# TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE

## Title
A visit ends when the place refuses the body, and the body looks elsewhere

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 7; src 60-150; layers 2

## Request Summary
A hungry body with goods to sell stands at a shop that does not serve it until it dies. Nothing is sold, nothing fails, and the visit never ends. Found by rpg-designer in the daily run 52629883173 (main 0f495adc03).

## Scope
1. A visit ends when the place can do nothing for this body now; being refused is one such case.
2. A refused service is a failed try, never a silent success: the project ends as failed, with its reason.
3. The next choice of a place reads the refusal, which is already written on the known place.
4. One rule for selling, buying, working, eating and a bed. No kind and no faction is named.

## Out of Scope
Whom a shop serves. The memory of a purchase refused for coin or stock (TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP); whoever comes second uses the first one's way to end a visit.

## Acceptance Criteria
- [x] The cause is shown on a trace before the change: the same sale asked again and again under one hunger project.
- [x] Real kernel, two kinds: a hungry body without coin but with goods, a shop that refuses it, and an inn with paid work that takes it. It leaves the shop and reaches the inn. Control: the shop serves it, and it sells.
- [x] A unit row for each of the five services.
- [x] A refusal does not bar the body from another shop, nor from this one once it is served there again.

## Related Tickets
- TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP (same family)
- TCK-20261123-A-NEED-PROJECT-ENDED-AT-A-BUILDING-THAT-CANNOT-SERVE-IT-IS-RECORDED-AS-COMPLETED (same lines; stays open, see plan.md)
- overlap scan: 2 hits, none duplicate (one is about wild bodies with two needs, one is a count of hungry bodies)

## Related Docs
docs/mechanics/04_strategic_cognition.md (needs and visits)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE/

## Related Code Areas
The arrival at a building, the building services, the sale plan, the choice of a known place

## Assumptions / Open Questions
Who holds the two shops, and that the two bodies carry goods, is inferred from the data, not seen.

## Durable state, lifecycle and clocks
Nothing new is stored: the refusal on the known place exists.

## Problem
Seen in the review records, both to the end of the run and past the starving line:
- urban_political seed 43, body 14, at the shop from tick 3,531 to 7,200, health 83 to 40;
- frontier_extended seed 42, body 17, from tick 5,780 to 7,200.

Read in the source (main, 2026-12-30), not on a trace: the visit asks for a sale as long as the body has goods the shop could pay for. That question never asks whether the shop serves this body. The service itself does ask, and then answers with nothing: no sale and no refusal, because only a bed records one.

## Approach
Ask at the arrival what the service asks, with the same function, and end the visit as failed when the answer is no.

## Revert Path
Revert the pull request.

## Implementation Notes

**Run 1 (plan.md steps 0 and 1; steps 2 and 3 not started).**

Decided:
- The packet carries `global_resources` as it carries `clans` and `guilds`. A dead duplicate `from dataclasses import replace` inside `ConcurrentExecutionAdapter.execute` went, so the function stays under its length ceiling.
- `known_sale_place` and `known_work_place` read SELL and WORK in this step already (step 2 keeps the holder judgement): with the new values written and the joint one still read alone, nothing would bar a refused place.
- `door_answer` compares `building.kind` as an attribute, not through `getattr`: the guard of `test_occupation_label_readers` is about an entity's kind.
- WORK's "can already pay a meal" is `admits(body, "EAT")`, as `shift_startable` asks it.

Tried and failed: a helper that spread the three registries into the packet; `test_executor_context_parity` reads the executor's text for `name=` arguments.

Left: steps 2 and 3. `shop_sale.shelves_take_nothing` has no caller any more (`shop_sale.py` is not in the plan's files).

Moved pins: none.

Changed old tests, each with its rule:
- one refusal per service (step 1 item 3): `test_sell_is_a_chosen_act`, `test_work_shift_pays_a_wage_from_the_inns_purse`, `test_hiring_and_shop_places_are_known_places`, `test_hunger_arrival_at_a_shop`, `test_a_full_shop_buys_only_what_fits`.
- the body's own matter writes nothing (rule 3: nothing to sell, not hungry): the same wage and hiring tests, whose bodies are now hungry or carry goods where a verdict is expected.
- `finished_visit` and the joint door check are gone (step 1 items 2 and 3): `test_building_services_land_with_their_action`, `test_a_full_shop_buys_only_what_fits`, `test_work_shift_pays_a_wage_from_the_inns_purse`.
- a place that cannot do it now is a failed try (step 1 item 2): `test_need_project_repoints_from_earn_to_consume` (COMPLETED to ABANDONED, WAY_CLOSED).
- the threat question moved into `door_answer`: `test_hunger_arrival_at_a_shop` patches it there.
- a new source file: `test_mechanism_registry_completeness_check` unbound count 298 to 299; rpg-planner binds `door_answer.py`.

**Run 2 (plan.md step 2, items 1 to 4; step 3 not started).**

Decided:
- `nearest_inn` takes `accept` as a required argument, as the plan's seam names it; `inn_in_reach` and `meal_position_after` pass `usable_for_meal`.
- Rule 8: "could finish a shift" is `shift_takeable`, the test the earn step uses; "for a meal" is `admits(EAT)`; a sale or a shift helps only a body that keeps coin. A refusal of SELL, WORK or MEAL leaves a place out even when its sign shows no service.
- `cognition_update_events` takes `prior_state` to tell a building target from a node or a walk; the event reads the refusals from this tick's cognition write when there is one.
- The Bible (ch04, known places) says which places are passed over.

Tried and failed: one run of engine, AI, kernel and scenario tests together passed its time limit; run by folder instead.

Left: step 3 (scenes, divergences 2.354 to 2.357, parity rows, the inn sentence in divergence 2.223 superseded there) and step 4. `tests/mechanic_scenarios` did not finish: stopped by the time limit at 65%, no failure shown up to there.

Moved pins: none seen in what ran.

Changed old tests, each with its rule:
- a farther inn in range stands in for a nearer one out of it (step 2 item 1): `test_hunger_arrival_at_a_shop` (two rows; the one-definition row's body now knows the inns, before it knew none).
- `nearest_inn` takes the test for a candidate (step 2 item 1): the two building-order rows of the same file.
- the holder as last seen bars the walk (step 2 item 2): `test_gear_offer` patches `sign_serves`.

**Run 3 (plan.md step 3, tests only).**

Decided:
- Scene 4 is staged at the later visit: the known place carries a refusal older (control: younger) than the recheck time. Run on from scene 1 instead, the body holds coin and a hostile holder on the sign, so the age would not be the one difference.
- The two kinds are a human and an orc, each with its own hostile holder. Both keep coin; a body that does not never sells, so no wolf.

Tried and failed: nothing; all ten scene rows passed on their first run.

What each control showed: 1, served, it sells at the near shop; 2, with coin at the near shop it sells there; 3, with room on the shelves it sells and starts no shift first; 4, inside the recheck time it is never at the shop's door, never targets it, and goes to the inn; 5, served, it sells.

Left: step 4. The whole of `tests/mechanic_scenarios` was not run in this run.

Moved pins: none seen in what ran.

Changed old tests, each with its rule: the threat question moved into `door_answer` (step 1): `test_a_broke_hungry_worker_earns_and_then_eats` patches it there; assertions unchanged.

## Test Summary
- Before the change, on a trace: body 14 stands at the shop that refuses it from tick 2,233 to 3,026 (investigation.md, cause 1).
- `tests/mechanic_scenarios/test_a_refused_visit_ends_and_the_body_goes_elsewhere.py`: five scenes on the real kernel, a human and an orc, each with a control.
- `tests/unit/engine/test_door_answer.py`: the answers of selling, work, meal, bed and membership, and that a refusal bars neither another shop nor this one once it serves. Buying is in `test_gear_offer.py`.
- mypy on the changed files: the same errors as main, file by file.
- Wide run (`tests/unit`, `tests/architecture`, not slow): 17644 passed, 5 skipped. Made just before the fixes that followed the design read; the engine, strategic, AI, docs and tools tests were repeated after them, 15458 passed. Four tool tests failed there, none of them on this change: the status page clock (repaired on main by #1538, passes after the merge), a test that needs its temporary folder under /tmp, and two that read the session records of this machine and fail the same way on plain main (a dead link left by a worker run).

## Files Changed
- `src/engine/door_answer.py` (new): one answer of a place to one service.
- `src/engine/building_arrival.py`, `known_places.py`, `work_shift.py`, `gear_offer.py`, `tactical_rest.py`, `src/ai/goals/opening_steps.py`, `scorers.py`: the arrival, the memory and the choice of a place read it.
- `src/core/worker_protocol.py`, `src/engine/executor.py`: the packet carries the treasuries.
- `src/observability/`: the event `visit_ended_unserved`.
- Law text in ch04, divergences 2.354 to 2.357, the parity row, `hunger_need_floor` in data.

## Completion Summary
A visit now ends when the place can do nothing for the body, with the reason on the ended project, and the next choice of a place passes over the one that refused. Selling, buying, working, eating, a bed and guild membership use the same answer at the door. The design was read twice; the faults found in the finished code were in the waiting part (TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE) and are fixed there.

Limit: a hungry body with coin can still stand all night at a place that gives no meal (TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL, filed).
