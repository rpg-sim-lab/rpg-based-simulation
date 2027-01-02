---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR
artifact_type: plan
tags: []
---
# Implementation Plan — TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR

## Summary
**In play:** a body whose sword or armour is half worn or worse goes to a smith it knows, stands there for 40 ticks, pays, and leaves with mended gear; with a repair kit it does this where it stands.
**Left out:** crafting, a smith's skill, leaving a thing at the smith, what a body strikes with while its weapon is broken, how fast gear wears.
Design: `rpg-designer-stamina-and-mending-v1.md`, points 7 to 12. Code read at `rpg-work-costs-stamina` 6c4bb47d33 (it contains main 5612b462eb). Nothing was run. Find the lines again by name when building. Ask for the design-fit review before code: this adds a sort of action and a kind of target that eating will reuse.

## Today
| Question | Answer | Where |
|---|---|---|
| What does a repair do? | In one tick it sets every slot below 100 to 100, also a slot with nothing in it | `engine/domain/core_actions.py:660-676` |
| What does it cost? | Half a coin for each missing point, whatever the thing is worth (50 for a broken rusted sword that costs 10) | `core_actions.py:672-673` |
| Who is paid? | The smith in reach; else a carried kit is used up, no coin moves; else nothing happens | `engine/repair.py:22-30` |
| Where is the bar used? | The router wants it full; the repair empties it; a repair with nothing worn takes 10 | `action_router.py:117`, `:144`; `repair.py:26, 28`; `core_actions.py:675` |
| Who starts it? | Nobody found in `src`. The adapter turns `REPAIR_GEAR` into `REPAIR`, and nothing makes that intent. The progression resolver writes `BLACKSMITH_REPAIR`, which nothing reads | `engine/intent/action_intent.py:175`; `domains/progression/resolver.py:48-53` |
| How does gear wear? | 1 for the weapon a landed blow; 0.5 for each of head, torso, legs of the one struck, but not for an ordinary attack (open ticket) | `engine/combat.py:208-224`; `known_limitations.md:277` |
| Whose is the wear? | The slot's, not the thing's: a new sword in a worn slot is as worn. A broken slot takes nothing new | `engine/patches.py:505-511`; `core/equipment.py:270-278` |

Two facts shape the plan. A body with a broken weapon can neither buy nor put on another one, so mending is its only way back. And at a building the action step knows one act only, the shift (`body_actions.py:86, 261-263`), so the request must say which act it wants.

## The shared core
Mending is one row: `{id: repair, sort: mend, ticks: 40, stamina_per_tick: 0.0, bar: waits, hit_share: 0.05, hit_points: 10.0, when_stopped: lost}`.
- **Length:** 40 for everybody. No `quicker_with`; an attribute can be named in the row later without code.
- **Stamina:** price 0, and the bar waits, so stamina comes back meanwhile (`action_apply.py:33-38`).
- **Broken off:** a hard hit, another choice, a step away, a smith that closes, collapse or death. Nothing is kept or paid. All of this is the common stop order (`body_actions.py:325-346`), unchanged.
- **Meaning in code:** the sort `mend` is one entry of `_SORTS` with the four questions every sort answers: what stands there, what refuses the start, which row and length, what it gives at its end.
- **Two targets:** the smith (`BUILDING`), or the body itself for a kit (new `TargetSort.SELF`, number = own id). Not `BODY`: that means a blow under way (`core/busy.py:62-74`). Eating carried food and putting on gear need `SELF` too.
- **The request names its act.** `requested_target` becomes a request of sort, target and `what`. "The same request" means all three are equal; the sort of a running action is read from its row. `REPAIR` with a `target_id` means that smith, without one the kit.
- **Values:** one new record, `data/content/actions/mend_settings.yaml`: `full_price_share: 0.5`, `least_price: 1`, `mend_at_or_below: 50`, `kit_item: repair_kit`. The sum stays in code.

**The sum** (pure, in `engine/mending.py`): worn pieces below 100, the weapon first, then the most worn, ties by slot name. Full price of a piece = `value x full_price_share`; for its missing points, that share of it. Go down the list while the budget lasts; the last piece may be mended in part. Price = the sum cut down to whole coins after rounding to 6 places (as wages do), at least `least_price`. Iron sword at 30: 28. Rusted at 0: 5. Leather at 0: 12. Use the item's `value`, not `list_price` (that has the shop's factor).

## Who decides, and when
The brain, through the gear goal's own scoring. No reflex, no new goal.
- A second row in `gear_settings.options`: `{id: mend, act: mend, places: [blacksmith], serves: REPAIR, bid_base: 20, bid_per_gain: 1, bid_cap: 40}`. The scorer needs no change: each row bids, the best wins (`ai/goals/gear_scorer.py:59-65`).
- The way's prospect (new row in `errand_ways.WAYS`) is None unless a worn piece is at 50 or less, and the body either carries a kit or keeps coin, knows an open smith and can pay that piece to above 50.
- Gain = the piece's `_wear_score` x missing share, the largest of the pieces that qualify. Iron sword at 30: 10 x 0.7, bid 27.
- Hunger, sleep and danger win over it through the same comparison as over buying. While the body mends, the brain is woken by the common list only (`engine/action_wake.py:33-57`).
- The errand ends ARRIVED when no worn piece is at 50 or less; REFUSED at a smith where nothing can be paid or done. Then that place rests 2400 ticks, one day, as shops do. A hard hit ends the action, not the errand: the body may come back.

## Durable state, saves, digest
- No new saved field. New values only: `TargetSort.SELF`, `ErrandAct.MEND`, and the row name in the action record that exists. The digest scheme stays as it is; hashes move only where a body mends.
- The catalog fingerprint moves (new rows), so the run identity moves.
- Old saves load. An old held `REPAIR` task has no target, so it reads as a kit request: with a kit it mends, without one it is refused and the body decides anew. One test.

**Other writers of what an end touches**
| Thing | Other writers in the same tick | Rule |
|---|---|---|
| Durability | wear from blows | Send the mended points as `durability_delta`, never `durability_set`: today's set would erase this tick's wear |
| Purse, smith's purse | fees, wages, sales, other customers | One transfer through the resolver (`conservation.py:376`); coin gone by then means refused, nothing mended, never below 0 |
| Kit | sale, theft | The same resolver: kit and mending together or not at all |
| Task and record | brain, danger reports, a new plan's stop | Only the body-action step starts, ends and clears, as today |

## Steps
Each is one worker run of about an hour. Paths are under `src/` unless a top folder is named.

### Step 1 — The request names its act (nothing changes in play)
**Files:** `core/busy.py`, `core/action_record.py`, `engine/pipeline_phases/body_actions.py`, `tests/unit/engine/test_body_actions.py`.
**Change:** Add `TargetSort.SELF`. Replace `requested_target` and `_sort_at` by one request (sort, target, `what`), chosen by the payload's action: `WORK` gives `work`, `INTERACT` gives `take`. Use it in `_chose_other`, `_start` and `_stop_or_end`.
**Do NOT touch:** rows, router, goals. If another ticket has built this core first, skip the step.
**Verify:** the older action tests pass unchanged; new: one building with two acts is two requests; `SELF` is neither a blow nor gathering.

### Step 2 — Values and the sum (nothing changes in play)
**Files:** `data/content/actions/{action_rows,mend_settings}.yaml`, `content/{action_schema,action_checks,actions,repository,matrix_settings}.py`, `core/equipment.py`, `engine/mending.py` (new), `docs/mechanics/content_usage_matrix.md`.
**Change:** Sort `mend` in the schema, `repair: mend` in `ROWS_THE_CODE_NAMES`, the row, the new one-record family following `action_settings`. Load checks name file and row: the kit is a known item, share above 0, least price at least 1, line between 0 and 100. In `core/equipment.py` a pure list of worn pieces with their wear (the errand layer may not import the engine). In `mending.py` the sum above.
**Do NOT touch:** `repair.py`, prices of things.
**Verify:** `test_action_rows.py`; new `tests/unit/content/test_mend_settings.py` (each wrong value refused by name, fingerprint moves) and `tests/unit/engine/test_mending.py` (28, 5, 12; weapon first; part; least price; budget 0; empty slot ignored).

### Step 3 — Mending takes 40 ticks
**Files:** `engine/pipeline_phases/{body_actions,actions}.py`, `engine/domain/{action_router,core_actions}.py`, `engine/{tactical,danger_reports,tactical_threat}.py`, `core/{busy,conservation}.py`, `engine/repair.py` (deleted), the older tests below.
**Change:** `REPAIR` only asks, as `WORK` does: add it to `ACTION_REQUESTS`, `ACTS_NEEDING_NO_BAR` and the lists that name `WORK` (`tactical.py:171`, `danger_reports.py:61`, `actions.py:84, 91`). Entry `mend` in `_SORTS`. Start and end ask the same question: smith open and serving (`service_building`), or kit in the bag, and something to mend within the budget. The end sends one transfer: the smith's as today (`TOWN_SERVICE`, `REPAIR`, now with `requires_payee`), the kit's through a small new resolver branch beside `_carried_food_result`. Transaction id `mend:<body>:<target>:<since_tick>`, like the wage's. Nothing payable: taken up, and counted in `rejections_delta` as no coin.
No start while an enemy that can strike the body from where it stands acts on it: one function made of `hostile_acts_on` and the enemy's reach, written for eating to reuse.
**Do NOT touch:** the common stop order, wear, EAT, EQUIP, crafting.
**Verify:** new unit tests in `test_body_actions.py`: start, end, each stop, coin gone or smith shut before the end, piece swapped meanwhile, wear in the last tick kept, bar untouched, old held task. A sword going from 0 to 100 gives its attack back in the same tick.

### Step 4 — The gear goal's second way
**Files:** `core/strategic.py`, `strategy/errand.py`, `engine/{errand_ways,mending}.py`, `data/content/strategy/gear_settings.yaml`, `tests/unit/engine/test_gear_mend_errand.py` (new), `tests/unit/content/test_gear_settings.py`.
**Change:** `ErrandAct.MEND` and its `ERRAND_ACTS` row. The way has `from_reach=True`, so a kit is used at once and a smith is walked to. The kit's errand target is a new id `mend_here` at the body's own tile (model: `rest_here`), passed through the same `accept`, so it rests too; it is present while the kit is carried. The act and its payload name the smith by `building:<id>`, as buying does.
**Do NOT touch:** `gear_scorer.py` beyond its first docstring, `buy`, bid numbers.
**Verify:** 50 bids, 51 does not; short of coin, no known smith, hostile holder: none; kit without coin bids; 27 for the sword; ARRIVED, REFUSED and the day's rest; the errand lives on while the body mends and after a hit.
**Goes wrong:** if `door_task` also asks about the enemy, one goblin nearby ends the errand as REFUSED for a day. Only the action step asks that.

### Step 5 — Scenes in the real kernel, default flags
**Files:** `tests/mechanic_scenarios/test_a_body_mends_its_worn_gear.py` (new; stage as `test_a_body_buys_better_gear.py`).
**Scenes:** a guard and an adventurer, iron sword at 30, a smith 8 tiles off, coin well above the kept-back part. Final result: walked, stood 40 ticks, sword exactly 100, purse 28 less, smith 28 more, errand ARRIVED, no second visit that day.
**Controls:** sword at 60 stays; no coin stays; a hard hit at tick 20 leaves sword and both purses unchanged; rusted at 0 costs 5; a wolf beside the same smith does nothing. Kit far from a smith: kit gone, no coin moved; with an enemy striking it, no start. One changed row value changes the length.
**Verify:** red first without the option row, then green.

### Step 6 — Daily count, docs, parity
**Files:** `observability/{review_record_rows,extraction/strategy}.py`, `tools/test_architecture/nightly_batch_activity.py` and one report table, docs below.
**Change:** Count by day and kind: pieces mended, worn pieces at 0, errands refused, second visits for one slot without a fight between. Docs: ch03 (:146, :155), ch04 (gear goal), `known_limitations.md:23`, `resource_conservation_contract.md`, ME-S24 ("at the end"), parity `town_resource.yaml`; one divergence for the price (next free number).
**Verify:** daily report tests, doc and parity checks. SimQ: this changes behaviour, so a sample is measured before the PR is called ready.

## Scope Guards
No crafting row, no smith skill, no thing left behind, no change to wear, to `buy`, to bid numbers, to other services' prices or to the dead progression path. No stamina price. No per-kind or per-role case: wolves drop out because they wear nothing and keep no coin.

## Dependency Map
1 > 3; 2 > 3 > 4 > 5; 6 needs 4. Steps 1 and 2 may run side by side. Merge all together: step 3 alone changes prices that nobody pays.

## Acceptance Criteria Map
| AC from ticket | Step(s) | Test |
|---|---|---|
| Two kinds walk, stand 40, sword 100, 28 coins | 3, 4, 5 | scene file |
| Controls: 60, no coin, hit at 20, rusted 5 | 2 to 5 | scene file, `test_mending.py` |
| Every length, price and limit a value; a wrong one names its row | 2 | `test_mend_settings.py`, `test_action_rows.py` |
| Watch: pieces a day, pieces at 0, second visits | 6 | daily report tests |

## Where it meets coming changes
- **Eating and gear leave the bar:** uses step 1, `SELF` and the "no start under blows" question. Whoever builds first makes them. Both change `body_actions.py` and the router: one after the other.
- **Each thing gets its own wear (part G1):** only the list of worn pieces and the delta change. Price, row and goal stay.
- **Wounds in kinds:** no shared field; both change the apply step's stats and the daily count, so the second to merge reruns the other's scene. A hard hit both wounds and stops mending; that is wanted.
- **Crafting for sale:** a row and sort of its own at the same smith, told apart by step 1. It can make kits. A smith's skill later fills `quicker_with` or the price.
- **Coin kept back:** `TCK-20261226-REPAIR-CRAFT-AND-PAID-NEWS-SPEND-COIN-KEPT-FOR-MEALS-AND-A-BED` wants the same for repair; question 1 settles its repair part here.

## Older tests that will change
| Test | Why |
|---|---|
| `unit/resource/test_durability_repair.py` `test_repair_cost_calculation` | old price, done in one tick |
| `unit/resource/test_rewards_repair_and_fees.py`, three repair tests | call `execute_repair`, which goes; expect 25 coins and a set to 100 |
| `unit/world/test_building_services_land_with_their_action.py:106` | repair no longer lands with its action |
| `mechanic_scenarios/test_act_proposal_services_once_through_the_real_tick.py:67` | 30 coins in one tick; then 24 for 40 to 100, after 40 ticks |
| `unit/content/test_gear_settings.py` | a second option |
| `architecture/test_no_new_hardcoded_gameplay_truth.py:66` | look only: `repair_kit` leaves the code |

## Questions for the designer
1. **Does mending spend coin kept for meals and a bed (20 coins)?** Suggested: no, as for buying, at the start and at the end. In play: a guard starts with exactly 20, so it mends only after earning. The daily count shows how often that leaves a broken sword in use.
2. **Does a body with a kit use it even beside a smith?** Suggested: yes, always the kit. It costs no coin. A merchant then uses up the kit it carries for trade.
3. **Until each thing has its own wear, a body can mend a rusted sword for 5 and then wear a steel one as good as new. Accept?** Suggested: yes, no guard against it; part G1 removes it.
4. **Mending an iron sword at 30 bids 27, buying a hunter blade (4 better) bids 24, so it mends first; only 8 or more better wins. Right?** Suggested: yes. The new blade would take over the worn slot anyway.

## Anti-Drift Notes
- Wrong in play: a body goes twice in a day for the same piece without a fight, or begins and breaks off three times in a row.
- Armour hardly wears today, so nearly all mending will be weapons until that ticket is done.
- Smiths gain a new income; show their purses in the world comparison.

## Rulings (rpg-designer, 2027-01-01 23:55)
1. The 20 coins kept for meals and a bed are not spent on mending. Check how a guard in today's worlds earns above 20; if he has no income, guards never mend: a named limit in the PR, and the fact goes to rpg-designer. No exception for him.
2. A carried kit is used also beside a smith: one rule.
3. Wear stays with the slot until part G1: a named limit.
4. Mending an iron sword worn to 30 (27) comes before buying one that is 4 better (24). A sword 8 or more better still wins.

## Rulings (design review, FIT_WITH_NOTES; rpg-planner, all taken). They win over the steps above.
1. Step 1: `find`, `refuse` and `plan` get the whole request, and the record saves `what`. The same target with a different `what` is another choice (test).
2. Step 3: "no start under blows" is a named condition of the row, from a closed list like `stopped_by` (for example `not_begun: [under_blows]`), asked once in the common `_start`. Mending's own refusal does not ask it. The schema files are part of the step.
3. Step 4: no `mend_here`. The target is the body itself through the existing `body_target(own id)`; test that the held bid and `present` accept it.
4. One function in `mending.py` answers the offer, the start, the end and the errand's "something to do". Mending is offered only if the sum that fits the budget lifts a piece from 50 or less to above 50; the gain comes from those pieces. Test: weapon 60, armour 30, little coin.
5. The item's own row names the action that uses it (as the eating page says); no `kit_item` in the mending settings.
6. A sort's end may return a reason, so that "no coin" at the end can be counted; eating and trade use it too.
7. The row's comment says that `places` and `serves` bind the smith only.
8. Blacksmiths also start with kits (two), not only merchants.
The kit's goal way stays in: the design wants it.

## Left for run 2
Steps 1 and 2 are built. Written but read by nobody yet:
- The row's `not_begun: [under_blows]`: step 3 asks it in `_start` (review ruling 2).
- The item's `used_by_action: repair`: step 3 finds the kit by it. No `kit_item` in the mending settings (review ruling 5, over "Values" and step 2 above).
- `engine/mending.py` (`mend_sum`) and `mend_settings.mend_at_or_below`: steps 3 and 4 call them (review ruling 4).
- Review ruling 7 (the comment that `places` and `serves` bind the smith only) belongs on the gear goal's `mend` row, which step 4 adds.
- Review ruling 8 (blacksmiths start with two kits) is not built.
- A row of sort `mend` has no entry in `_SORTS` until step 3; nothing asks for it before then.
