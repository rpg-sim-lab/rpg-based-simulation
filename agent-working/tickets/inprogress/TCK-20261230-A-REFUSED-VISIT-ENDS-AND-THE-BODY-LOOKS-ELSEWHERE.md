---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
phase: inprogress
date: 2026-12-30
tags: []
---

# TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE

## Title
A visit ends when the place refuses the body, and the body looks elsewhere

## Status
INPROGRESS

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
- [ ] The cause is shown on a trace before the change: the same sale asked again and again under one hunger project.
- [ ] Real kernel, two kinds: a hungry body without coin but with goods, a shop that refuses it, and an inn with paid work that takes it. It leaves the shop and reaches the inn. Control: the shop serves it, and it sells.
- [ ] A unit row for each of the five services.
- [ ] A refusal does not bar the body from another shop, nor from this one once it is served there again.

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

## Test Summary

## Files Changed

## Completion Summary
