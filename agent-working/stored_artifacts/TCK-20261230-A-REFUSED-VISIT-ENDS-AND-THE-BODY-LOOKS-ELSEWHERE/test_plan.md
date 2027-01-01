---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
date: 2027-01-01
tags: []
---

# Test plan

## Scenes, real kernel (`tests/helpers/scenario.py`), two kinds each
| # | Scene | Passes when | Control (one difference) |
|---|---|---|---|
| 1 | hungry, no coin, goods; the near shop's holder is hostile; an inn hires | it leaves the shop, works, is paid and eats | the shop serves it: it sells |
| 2 | the near shop has one coin, a farther one has enough | it sells at the farther one | the near shop has enough |
| 3 | a shop that hires but cannot buy | it works there | the shop can buy: it sells |
| 4 | scene 1, then the shop serves it after the recheck time | it sells there | inside the recheck time it does not come back |
| 5 | the refusing shop is the only known place, by day | it searches elsewhere and is not at that door again inside the recheck time | the shop serves it |

## Unit rows
- `door_answer`: every service with every answer it can give.
- Which answer wins when two hold, in the order of the plan's table. A fed body at a shop without coin, at a hostile shop and at a closed inn ends COMPLETED. Under a threat the visit waits also with a hostile holder, with a shift it would not survive and with a wage that cannot be paid. A closed employer: CANNOT_NOW. Kept from today: a fed body without coin starts no shift; a body that keeps no coin is not "refused"; it rests where it rests today; a building without declared beds.
- The end of a hunger visit for each answer; WAIT keeps it; a body that sold enough for a meal ends COMPLETED; no coin for a bed ends WAY_CLOSED and writes nothing.
- A worker packet: WORK at a building with open maintenance, a holder and a purse below the wage gives the same answer as the state; the same case through the arrival under both executors; the packet cannot be written to; the choice of a place does not change with a distant treasury.
- Rule 3: nothing to sell, not hungry, no coin for a meal or a bed: no refusal is written.
- A refusal of SELL leaves WORK open at that place, and the reverse; both leave other places open.
- An old save: the single tick, and a tuple holding the joint value. Each bars selling and working until the recheck time, then neither.
- The inn: the near one out of range or refused, the farther one is taken; the same inn for `inn_in_reach` and `meal_position_after`; the same on a worker packet.
- Rule 8, both parts; a building whose services were not seen stays.
- Sale, work and gear choice: the holder as last seen; the present holder at the door; after the body sees the place again under another holder, the choice changes with it.
- The event: once per ended visit, with place, need, reason and the refusals in force; empty list for a place not remembered; none for a served visit and none for an ended project without a building; `latest_intent_results` unchanged.
- Ticket 20261214: two inns, sleep and recover; near one refused, closed, out of range; control.

## Existing tests that will change on purpose
Those that assert the joint refusal is written (`test_hiring_and_shop_places_are_known_places.py`, `test_sell_is_a_chosen_act.py`, `test_work_shift_pays_a_wage_from_the_inns_purse.py`, `test_hunger_arrival_at_a_shop.py`, `test_a_full_shop_buys_only_what_fits.py`, `test_building_services_land_with_their_action.py`), and `test_a_shop_arrival_gives_the_shift_when_the_nearest_inn_is_out_of_range_even_if_a_farther_one_is_in_it`, which fixes the wording this plan corrects. Each change names the rule it follows. A test that fails for another reason is a finding, not an edit.

Step 2 also runs `tests/simulation_quality` and `tests/unit/observability`.

## Not run
No full-world comparison. The daily run after the merge shows the watch line: nobody at a door that refused it for more than 50 ticks; meals, sales and sleep per day do not fall; tiles walked do not jump.
