---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
date: 2027-01-01
tags: []
---

# Design-fit reply, second run (architecture-reviewer, on the corrected plan in the working tree, 2027-01-01)

```
DESIGN-FIT TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
Identity: (known place, service) on the body's own memory; no new record
Lifecycle: written at the door, cleared by a yes, not in force after place_recheck_ticks (600); goes with the known place
Consumers: eating takes time (TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC item 3) unchanged yes; trade takes time (item 4) unchanged no: a purchase needs a BUY row
Coupling: none
Accepted coupling: none
Seams: door_answer, visit_answers, nearest_inn, refused_for: neutral
Principles: P3, P5, P6, P7 met; none found broken
Verdict: FIT
Reason: one neutral answer function and one owner per fact; the answer table needs five corrections of wording before code, none of them changes the design.
```

The six changes of the first reply are in the plan. FIT is about the design. The table still gives some cases another answer than today without saying so; a worker who follows it to the letter would build these in.

## Correct in the plan before code (table and the end of a visit)

1. **A fed body's visit no longer ends COMPLETED.** Today a body below `HUNGER_NEED_FLOOR` that gets no sale ends COMPLETED (`src/engine/building_arrival.py:91`). In the table SELL never asks about hunger, and for MEAL and WORK rows 3 and 4 come before "not hungry". So a fed body ends ABANDONED, with an "unserved" event, in these cases: goods and a shop without coin; a hostile shop; a closed inn. Its need is met, so that end is false.
   Change, one sentence in step 1 item 2: "A body that is no longer hungry ends COMPLETED whatever the answers are, unless a sale is a YES." What the door said about the place is still remembered.

2. **BED: row 5 takes cases that row 8 and row 2 promise to YES.** The first row that holds wins, so a body without coin gets OWN_MATTER and ends WAY_CLOSED at a building without declared beds, at a building that does not work, and when it is a body that keeps no coin. Today all three rest. `no_bed_for` covers only a working building with beds and a body that keeps coin. In play this is rare now (the one inn type has 10 beds), but tests and the docstring hold it.
   Change, the whole BED column: "`no_bed_for` is false: YES. Otherwise FULL when `finds_no_bed`, else OWN_MATTER (no coin)." Row 1 goes too: today the kind of the building is not asked, and the plan gives no end for NOT_OFFERED at a bed. This order also keeps a full inn remembered for a body without coin, as today and as rule 3 of the page says.

3. **WORK under a threat.** Today the visit waits under a threat also when the holder is hostile, when the body would not finish the shift alive, and when the wage cannot be paid. In the table, rows 3 and 5 end the first two. For the third, row 6 says "only a present threat", so the case falls to row 7 and ends too, although 6 stands before 7. Rule 5 of the page says: a present threat does not end a visit, as today.
   Change: put WAIT for WORK directly after NOT_OFFERED, "keeps no coin", "not hungry" and "can already pay a meal", before REFUSED, and drop "only". Then a threat hides the other answers until it is gone; the refusal is written after that. If hostile ground should end the visit even under a threat, write that as a wanted change instead.

4. **A closed employer never gets CANNOT_NOW.** `offers_work` already contains "working" (`src/engine/building_services.py:56-58`). If row 1 uses it, a closed smithy is NOT_OFFERED, the visit ends COMPLETED and nothing is remembered, against row 4 and the page ("not working": abandoned, remembered).
   Change: row 1 for WORK reads "declares no work (`maintenance_open` or `hires_for_pay`), working or not".

5. **"This place gives none" can be read as a closed inn.** A body with coin at a closed inn would then end COMPLETED, unfed. Change: "and MEAL is NOT_OFFERED here".

## Wanted changes the plan should name, so that nobody takes them for faults
- A body with coin at a closed inn: today it asks for the meal again and again; now the visit ends WAY_CLOSED.
- A hostile shop and nothing to sell: today COMPLETED, now REFUSED.
- A shop with some coin, but less than one unit costs: today not a refusal, now one.

## A worker can settle
- `HUNGER_NEED_FLOOR` lives in `building_arrival.py`, which will import `door_answer`. The constant must move to `door_answer.py` or lower, or the import is a cycle. Two lists under `tests/architecture/` name its file (`tuning_literal_baseline.yaml:204`, `tuning_literal_allowlist.yaml:192`).
- `arrival_refusals` keeps its guards: a lodged body is at no door, and MEMBERSHIP is judged only at a guild hall.
- Test rows for corrections 1 to 5; the test plan has no row yet for a fed body at a shop without coin, for the three threat cases or for a closed employer.

## How checked
By running today's arrival on small hand-made states, no simulation: a fed body at a shop without coin and at a closed inn (COMPLETED); a hungry body with coin at a closed inn (EAT); a body without coin for a bed at an inn without beds and at a closed one (REST), and at a working one (WAY_CLOSED); a wolf at an inn with beds (REST); a threat with a payable shift, an unsurvivable one, an empty purse and a hostile holder (waits in all four; threat and holder were stubbed); `offers_work` on a closed employer (False). By reading: the corrected plan, test plan and page, and the predicates behind each row. No test was run.

---

# First reply, kept as written (on the plan at a293fe8d1)

```
DESIGN-FIT TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
Identity: (known place, service) on the body's own memory; no new record
Lifecycle: written at the door, cleared by a yes, not in force after place_recheck_ticks (600); goes with the known place
Consumers: eating takes time (TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC item 3) unchanged yes; trade takes time (item 4) unchanged no: a sale yes, a purchase needs a BUY row
Coupling: none found
Accepted coupling: none
Seams: door_answer(state, body, building, service): neutral. No seam list in plan.md
Principles: P3, P5, P6, P7 met; none found broken
Verdict: NOT REVIEWABLE: no seam list. Planner: add each added function or seam called from outside its module, with its signature, and rerun.
Reason: the shape fits; the plan lacks the seam list and has five faults to correct before code.
```

**How to read the verdict.** The role card allows no verdict without a seam list, so the formal result is NOT REVIEWABLE, which is not a pass. My reading of the design itself: the shape fits (one answer function, one fact in one place, no new state). I found no coupling to a kind or a use case and no owner question. With the changes below I expect FIT. The caller asked for a check against the code, so I read source and wrote this file, which the card's short form does not do.

## The five claims

| Claim | Result |
|---|---|
| Verdict writer and arrival read the same state in a tick | True |
| So the refusal is written in the tick the visit ends | False in general: usually written earlier (change 2) |
| The answer function can run on a WorkerPacket | False for WORK (change 3) |
| "Served before" works for a sale and a shift | False for both (change 1) |
| The event can be derived from records, without new state | True, but not from "the new refusals" (change 2) |
| All callers covered, no case lost | No (changes 4 and 5) |

## Must change in the plan before code

### 1. The "served before" test is never true for a sale or a shift
- Where: plan step 1 item 2; `src/engine/pipeline_phases/actions.py:81` (`_survival_action_ends`); `src/engine/pipeline_phases/body_actions.py` (`_Turn.applied_to`, 120-134); `src/engine/building_arrival.py` (`_bed_arrival`).
- What goes wrong: a successful SELL or EAT ends its task, so no held act with SUCCESS is left. A shift empties the task at its start and leaves only an "action ended" mark. Only a bed rest keeps the mark. A body that sold half its bag and emptied the shop's purse therefore ends ABANDONED / WAY_CLOSED and is recorded as unserved. So does a body that worked a shift and still carries goods the shop cannot buy. Also, `execute_survival` reports SUCCESS for a SELL that moved nothing (`src/engine/domain/core_actions.py:164`), so a kept mark would not prove a sale either.
- Smallest change: drop the test for SELL and WORK and keep it for the bed. Judge by what the body holds: a hunger visit ends COMPLETED when only OWN_MATTER and NOT_OFFERED are left, **or** when the body can now pay for a meal (`admits(EAT)`) and MEAL is NOT_OFFERED here, since selling and working were only the way to that coin. A "no" heard for one service is still remembered by itself.
- Left over: a body that sold something, cannot yet pay a meal and finds the purse empty ends WAY_CLOSED. That is honest (the need is unmet), but it departs from "If one said yes, the visit was served" (design page rule 4). Ask rpg-designer for that one sentence.

### 2. The event reads the wrong source, and the sentence on timing is wrong
- Where: plan step 1 item 3 (last sentences) and step 2 item 5; `src/engine/known_places.py:747-764`; `src/engine/scheduler.py:198`.
- What goes wrong: the phase judges the door every tick, while the arrival runs only when the body's brain is due (every 10 ticks by default, more under load). So the refusal is normally written before the visit ends. `with_refusals` then keeps the first tick inside the 600. In the ending tick there is usually no new refusal, and the event's list would be empty.
- Smallest change: take the services whose refusal is **in force** on that place at the end tick (`refused_for`), not the difference. Say "at the latest in the tick in which the visit ends". Emit only for a project whose active objective is a building, because nodes, carcasses, full lodgings and guild joins also end WAY_CLOSED. Say what the event shows when the place is not among the known places (place and `ended_by`, no services).
- No harm to the next choice: the goal pass of the ending tick does not see a refusal staged in that same tick, but `goal_end.without_repeat` already stops the same kind at the same target from being chosen again in that tick.

### 3. A worker packet does not carry what WORK needs; the read stops the run
- Where: plan step 1 item 4; `src/engine/work_shift.py:48-56` (`_can_pay_shift`); `src/core/worker_protocol.py:55-109`; `src/engine/executor.py:285-335`.
- What goes wrong: for a building with maintenance still open, a purse below the wage and a region with a holder, the function reads `state.global_resources`. The packet has no such field and raises `PacketFieldMissingError`. This fault exists on main through `shift_startable`. `door_answer` asks the question for more bodies, so it is met more often.
- Smallest change: carry `global_resources` in the packet (`worker_protocol.py` and `executor.py`), add both to the plan's file list, and add a packet test for exactly that building. Neither file is on the not-touched list, but the plan's own list does not name them, so clear them with rpg-planner first.

### 4. The table loses cases that the present code handles
- **Not hungry, for WORK.** Today `building_arrival.py` ends the visit below `HUNGER_NEED_FLOOR` before meal and work. The plan names "not hungry" only for MEAL. `shift_startable` says yes for a fed, broke body, so it would start a shift. Change: "not hungry" is OWN_MATTER for WORK too. SELL is asked before that floor today; keep it so.
- **A body that keeps no coin.** `serves` is false for it (`src/engine/serves.py:62`), so SELL, WORK and MEMBERSHIP would say REFUSED and blame the place. Change: test `keeps_coin` first and give OWN_MATTER; REFUSED only when `held_against` is true.
- **A present threat.** The text says "not an answer", yet the function must return something. Change: add a seventh value (WAIT); it writes nothing and keeps the visit.
- **Beds.** `no_bed_for` does not refuse a body without coin keeping, a body already lodged there, or a building without declared beds (`service_admission.py:88-101`). They rest there today. Change: state YES for these three. Say also whether "not working" for a bed is a wanted change; today it is not asked.
- **Own matter at a bed.** A tired body without coin would end COMPLETED although it did not sleep; today it ends WAY_CLOSED. Change: for fatigue and recover, OWN_MATTER ends ABANDONED / WAY_CLOSED and remembers nothing.
- **Order of the answers.** An enemy-held shop and nothing to sell: REFUSED or OWN_MATTER? Change: state one order. Suggested: NOT_OFFERED, body keeps no coin, REFUSED, not working, other OWN_MATTER, WAIT, CANNOT_NOW or FULL, YES.
- **Which services a visit asks.** The arrival and `arrival_refusals` must ask the same list. Change: one function in `door_answer.py` returns the ordered answers of a visit; both call it, neither keeps its own list.

### 5. The sale and work choices do not read the holder as last seen; one name is wrong
- Where: plan step 2 items 2 and 4; `src/engine/known_places.py:773-793`; `src/ai/goals/guild_join_scorer.py:32`.
- What goes wrong: there is no `known_shop_that_buys`; the function is `known_sale_place`. Item 4 says the gear shop judges the holder "as the sale choice does", but the sale choice does not judge it. Only the guild hall uses `sign_serves`. The design page's reader test (c) is thus not true today for sale and work, and a body keeps walking to a shop it saw in enemy hands.
- Smallest change: correct the name; add `sign_serves` to `known_sale_place` and `known_work_place`; let `known_gear_shop` use the same test. On the design page, "Two readers change" becomes four.

### 6. Add the seam list
- `door_answer(state, body, building, service)`, the function of change 4 that returns a visit's answers, `nearest_inn` with its new test parameter, and any other function called from outside its module, each with its full signature. The two callers of `nearest_inn` need one shared test, so name it there.

## A worker can settle these
- An empty `serves` on a sign means "serves none of these" as well as "not seen", for example at a guild hall (rule 8, "no service seen yet stays"). Letting it stay is acceptable.
- "The step to a meal in reach stays": today the re-point happens only at a building that offers work; at a shop the visit ends COMPLETED. Keep both.
- `tactical_objective.py:318` takes only the answer EAT and drops an end; the normal path asks again. Keep it, with a test.
- The guild join ends WAY_CLOSED at a hall that does not serve (`src/engine/pipeline_phases/guild_join.py:86`), where the table says REFUSED. Either leave it and say so in the ticket, or make it use the answer.
- The `ProjectEnd` docstrings for REFUSED and WAY_CLOSED name their uses; update both.
- TCK-20261123-A-NEED-PROJECT-ENDED-AT-A-BUILDING-THAT-CANNOT-SERVE-IT-IS-RECORDED-AS-COMPLETED still has status OPEN and asks for the honest end at the same call sites. The planner decides whether this PR closes it.
- After a yes, only the new value is cleared; an old `TRADE_OR_WORK` bars until its time ends. That is as settled.

## Sound as planned
- Ownership: the refusal stays on the known place, with one writer. The ended errand and the place experience are untouched.
- Old saves: `checkpoint_fields.py:95-99` takes both the old single tick and the tuple; added enum values do not change the checkpoint schema.
- Imports: a lazy import of `door_answer` from `known_places` follows the present pattern; I see no cycle.
- Bed counting works on a packet (`all_entities` is carried).
- A hunger project ended REFUSED is not read as a resting errand (`src/strategy/errand.py` filters by kind and act).

## Checked by running (small read-only scripts, no simulation)
- Packet: `shift_startable` on a maintenance building, empty purse, held region: the state answers False, the packet raises `PacketFieldMissingError`. For commercial work only it does not raise.
- `_survival_action_ends`: True for SELL and EAT, False for REST_AWAKE.
- `with_refusals` at tick 100 and again at 109: tick 100 stays and the same object comes back.
- `known_shop_that_buys` does not exist. With the sign's holder set hostile (the relation was stubbed), `sign_serves` is False and `known_sale_place` still returns the shop.
- A wolf: `serves` False, `no_bed_for` False.
- A fed, broke body at a hiring smithy: today the visit ends COMPLETED, while `shift_startable` says True.
- `building_arrival` and `known_places` each import alone today.

## Checked by reading only
The body-action end of a shift, the brain's cadence, the goal pass and its repeat guard, the work choice's holder test, the checkpoint loader, the import order with the new module, the event extraction and the callers. No test was run and no old save was loaded.

# Design-fit reply on step 4, the waiting body (architecture-reviewer, fresh, 2027-01-01)

Verdict: FIT with notes. No coupling and no question for the owner. All six notes are in the plan:
1. The goal pass of the same tick does not see the refusal; `without_repeat` stops the same place. Said in 4c, with a test.
2. One service is too little, the crowd stands at the place: `leaves_crowd` returns every service the project kind could choose the place for.
3. Nothing would rest the shop for the gear errand: it is not part of the rule.
4. The give-up record is filed by the oscillation replan only, not by the wait replan: counted first, and a stop if most stands file nothing.
5. The chain of filings would break for a slow body at 30 ticks: it uses the 200 ticks of one pursuit.
6. The chain rule has one owner, `experience_due.waiting_since`.
