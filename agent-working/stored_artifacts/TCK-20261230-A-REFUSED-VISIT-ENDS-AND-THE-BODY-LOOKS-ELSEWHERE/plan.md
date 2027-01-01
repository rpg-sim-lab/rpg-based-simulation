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
| TCK-20261123-A-NEED-PROJECT-ENDED-AT-A-BUILDING-THAT-CANNOT-SERVE-IT-IS-RECORDED-AS-COMPLETED | not closed. The same lines; this PR gives the honest end where the place said no. A hungry body whose own matter stood in the way still ends COMPLETED; that change is the older ticket's, with its own owner question |
| TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE | not here until the owner has said yes |

## Step 0: the worker packet carries the treasuries (first commit, alone)
A fault of main: in a worker, "can this building pay a shift" reads `global_resources`, which `WorkerPacket` does not declare, and the run stops with `PacketFieldMissingError` (open maintenance, a holder, a purse below the wage). Files `core/worker_protocol.py` and `engine/executor.py`, cleared by rpg-planner, whose conditions are:
- the value is `state.global_resources` of the read-only state, passed as `clans` and `guilds` are: no copy per packet, no default in the executor that hides a missing value;
- its own commit, first in the branch, the fault in its message, so that it can become a small PR alone if a daily run stops on it;
- the packet holds the state's values and cannot be written to; the real case, through the arrival, gives the same answer under the sequential and the concurrent executor;
- a treasury is read only at the door: the choice of a place does not change when a distant treasury changes (test);
- the packet's field list in `docs/engine/contracts/worker_contract.md` follows. No pin may move from this commit alone; if one does, the worker stops.

## Step 1: one answer at the door (ticket 20261230)
1. New `src/engine/door_answer.py`, pure, no state kept. `door_answer` says what one place does for one body now, for one service; `visit_answers` gives the answers of all services a need asks at that place, in order. The arrival and the memory both call `visit_answers`; neither keeps a list of its own. They call the predicates the services use and copy none.

   Answers per service, tested from left to right; the first that holds wins:

| Service | Order |
|---|---|
| SELL | not a shop: NOT_OFFERED. Keeps no coin: OWN_MATTER. Holder hostile (`serves`): REFUSED. Not working: CANNOT_NOW. Nothing to spare: OWN_MATTER. No sale would happen (the purse buys no unit, the shelves hold none): CANNOT_NOW. Else YES |
| WORK | declares no work (`maintenance_open` or `hires_for_pay`, working or not): NOT_OFFERED. Keeps no coin, not hungry, or can already pay a meal: OWN_MATTER. Not working: CANNOT_NOW. A present threat (`held_work_is_threatened`): WAIT. Holder hostile: REFUSED. Would not finish alive or awake: OWN_MATTER. The wage cannot be paid: CANNOT_NOW. Else YES |
| MEAL | not an inn: NOT_OFFERED. Keeps no coin, not hungry, diet, or no coin for it: OWN_MATTER. Not working: CANNOT_NOW. Else YES. The holder is not asked, as today |
| BED | `no_bed_for` is false: YES, as today (also a body that keeps no coin, a building without declared beds or not working, a body already lodged there). Else FULL when `finds_no_bed`, else OWN_MATTER (no coin). The holder is not asked, as today |

   "Hungry" means hunger at or above one number, 20, written twice today: `HUNGER_NEED_FLOOR` in `building_arrival` and by hand in `EatScorer.score`. It goes into `data/content/strategy/decision_settings.yaml` as `hunger_need_floor` and is read through `decision_settings()`; both places and `door_answer` read it (ruling of rpg-planner; such values live in data, #715 6997644382). In `scorers.py` only that one line changes; the 20.0 in `intelligence.py` stays. Rows whose literal is gone leave `tests/architecture/tuning_literal_allowlist.yaml`; the baseline file is never touched. Own commit, before the rest of this step. The value stays 20, so no behaviour changes; a pin that holds only the catalog's fingerprint may move.

   MEMBERSHIP: REFUSED when `serves` is false, else YES. The join phase keeps its own end (`WAY_CLOSED`); only the memory reads the answer.
2. `building_arrival`. `_hunger_arrival` asks SELL, MEAL, WORK in today's order and does the first YES. WAIT keeps the visit. The step to a meal in reach stays where it is: re-pointed at a building with work, ended at a shop. With no YES and no WAIT:
   - COMPLETED, as today, when the body is no longer hungry, whatever the answers are (a refusal is still remembered); when only OWN_MATTER and NOT_OFFERED are left; or when the body can now pay a meal and MEAL is NOT_OFFERED here;
   - else ABANDONED through `end_record`: `REFUSED` if one answer was REFUSED, otherwise `WAY_CLOSED`.

   Three ends change on purpose: a body with coin at a closed inn asked for the meal again and again and now ends `WAY_CLOSED`; a hungry body with nothing to sell at a hostile shop ended COMPLETED and now ends `REFUSED`; a shop whose coin is below one unit's price was no refusal and now is one.

   No "was it served before" test: a sale or a meal ends its task and a shift empties it, so nothing would show it. The case left: a body sold a part, still cannot pay a meal and the purse is empty. It ends `WAY_CLOSED` and the shop rests for SELL, which is what sends it on.
   `_bed_arrival` asks the same function. FULL and no coin both end ABANDONED, `WAY_CLOSED`, as today; only FULL is remembered. Its test for a rest already served stays. `finished_visit` and its second question go. `tactical_objective` (not touched) keeps reading the EAT answer only, with a test.
3. `core/cognition.RefusalPurpose`: new values for SELL, WORK and MEAL. `TRADE_OR_WORK` stays for reading only. `known_places.arrival_refusals` writes `visit_answers`: REFUSED, CANNOT_NOW and FULL write the tick, YES clears, the others write nothing. `_refused_at_the_door` goes. `refused_for` also reads `TRADE_OR_WORK` for SELL and for WORK, until its time is over.
   The door is judged every tick, the arrival only when the brain is due; both read the same committed state. So the refusal stands at the latest in the tick in which the visit ends. The first tick is kept, as today.
   A body without the coin for a bed no longer marks the inn (rule 3). It does not walk back: `known_bed` tests the coin first.
4. **Worker packet** (step 0). The question whether a wage can be paid reads `global_resources` when the building has open maintenance and a holder. `WorkerPacket` does not carry it, so the read stops the run. main has this fault through `shift_startable`; asking WORK more often makes it likelier. `known_places` imports `door_answer` lazily, as it does the two predicates today.
5. The docstrings of `ProjectEnd.REFUSED` and `WAY_CLOSED` name the new users.

## Step 2: the choice of a place (ticket 20261230)
1. `work_shift.nearest_inn` takes a test for the candidate, used before the nearest is taken. Its two callers, `inn_in_reach` and `meal_position_after`, pass the one test `usable_for_meal`: not refused for MEAL, inside the body's range. So the sum "do I reach the meal alive" is made for the inn the body walks to. The walk over `state.buildings` and the tie rule stay. The sentence that a farther inn does not stand in for a nearer one goes, also in the Bible if it says so.
2. `known_sale_place` and `known_work_place` read SELL and WORK, and judge the holder as last seen (`serves.sign_serves`), which today only the guild hall does. `gear_offer.known_gear_shop` does the same in place of the present holder. At the shop the purchase keeps asking `serves`, so a refused errand still ends REFUSED and rests the shop. Only the shop choice: `better_gear` and the worth of a weapon are not touched.
3. `opening_steps._nearest_known_settlement_place` (rule 8) leaves out a building refused for SELL, WORK or MEAL inside the recheck time, and one whose shown services cannot help the body as it is now: for SELL it has something to spare, for a meal `admits(EAT)`, for work it could finish a shift. An empty service list on the sign stays, whatever its reason.
4. Event `visit_ended_unserved`, a new type with its row in the event ledger and its row, or a stated reason, in the scorer's list of unscored events; on the change only, in `observability/extraction/strategy.py`. For a project whose objective is a building and that ends `REFUSED` or `WAY_CLOSED`: body, place, need, `ended_by`, and the services refused on that place and still in force at that tick. A place the body does not remember gives an empty list. Nothing new is stored. The page says "in the existing rejection record"; that one is a counter by reason and cannot name a place, so the event replaces it. It adds nothing to `latest_intent_results`, so the limit that ends a goal after repeated rejections does not see it.

## Step 3: scenes, the other tickets, docs
Scenes and rows: `test_plan.md`. Docs: ch04 (needs and visits; the inn sentence), the design page, divergences 2.354 (the end of a visit), 2.355 (one refusal per service), 2.356 (the inn for a meal), 2.357 (the search's first step), parity rows, event catalogue.

## Seams (called from outside their module)
| Function | Signature | Called by |
|---|---|---|
| `door_answer.door_answer` | `(state: Any, body: Any, building: Any, service: RefusalPurpose) -> DoorAnswer` | `visit_answers`, `building_arrival` (bed) |
| `door_answer.visit_answers` | `(state: Any, body: Any, building: Any, need: str) -> Tuple[Tuple[RefusalPurpose, DoorAnswer], ...]` | `building_arrival`, `known_places` |
| `work_shift.nearest_inn` | `(state: Any, pos: Any, subject: Any, accept: Callable[[KnownPlace], bool]) -> Optional[Any]` | its own module, tests |
| `known_places.refused_for` | unchanged: `(place, purpose, tick, settings) -> bool` | plus `work_shift`, `opening_steps`, the event |

`work_shift.usable_for_meal(state: Any, subject: Any, place: KnownPlace) -> bool` is used inside its module only. `DoorAnswer` is an enum, never saved.

## Files
`src/engine/`: door_answer (new), building_arrival, known_places, work_shift, gear_offer (`known_gear_shop` only), executor (one packet field), building_services or service_admission only if a predicate must be split for its reason. `src/core/`: cognition (enum values), worker_protocol (one packet field), strategic (two docstring lines). `src/ai/goals/`: opening_steps, scorers (one line, the hunger floor), ways (only if the signature moves). `src/content/decision_settings.py`, its record's schema and `src/core/decision_bids.py` with `data/content/strategy/decision_settings.yaml` (one value). `src/observability/extraction/strategy.py` and the event registration. Tests, docs, allowlists that name the moved functions.

**Not touched** (other work is running there): engine movement, legality, interruption, action_wake, tactical, combat, swing, patches, checkpoint, checkpoint_fields, evolution; pipeline phases actions, body_actions, movement, interactions; core busy, state, updates; species, skill and action rows; generated worlds. If a step needs one, the worker stops and the planner asks rpg-planner.

## Limits
No new saved field, no state-hash version, no random draw, no kind or faction named, no new number. Saved contents differ, so a world pin may move. It is re-recorded only after the first differing tick is shown to be such a refusal, each named in the ticket and the PR. Step 0, the move of the value and the rest of step 1 are separate commits, so a moved pin can be traced to one of them.

## What changes in play, for the PR body, in this order
1. A body no longer sets out to sell, work or buy gear at a place it last saw in hostile hands. This changes more walks than the refused visit itself.
2. A refused visit ends, and the body goes elsewhere.
3. The three ends that change on purpose (step 1, item 2).
4. A farther inn in range now stands in for a nearer one out of it. One old test asserted the opposite; it is turned round, and the PR says so in plain words.

Each change to an old test names its rule in the ticket and the PR body. Divergence 2.358 is reserved for the waiting body, if the owner says yes.

## Revert
Revert the PR. A save written meanwhile holds refusal values the old code does not know; worlds are remade, not carried back.

## Runs
Three worker runs (steps 0 and 1 together, then 2, then 3), one at a time, each ending with a hand-on note. Main is merged in before each if it moved; birth talent is expected meanwhile. Steps 1 and 2 are not merged alone: after step 1 a refused body leaves, and only step 2 stops its search leading back.
