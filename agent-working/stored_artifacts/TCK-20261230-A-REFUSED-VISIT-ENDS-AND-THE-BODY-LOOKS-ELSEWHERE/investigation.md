---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
date: 2027-01-01
tags: []
---

# Investigation

Main 286331061. Records: daily run 52855949012 (sha 8b4790b6c). "Shown" = run on the compiled world urban_political seed 43 through the real functions; "read" = source only.

1. **Refused seller (shown).** Body 14, no coin, hunger 85 to 100, stands at shop 20006 (62,23) from tick 2,233 to 3,026 (trace). `serves` is false. `finished_visit` asks `plan_sale`, which does not ask `serves`, so the arrival issues SELL; `service_building` finds no building for it and the act does nothing. `arrival_refusals` writes the refusal; nothing ends the project. Control, body 1 at the same shop: served and sold.
2. **Meals do not have this loop (shown).** `service_building` asks `serves` only for SELL and BUY. Body 14 with 100 coin gets its meal at inn 20007 although the holder is hostile; without coin the visit ends. Hence no REFUSED for a meal or a bed in the plan.
3. **The inn for a meal (shown).** `nearest_inn` takes the nearest known inn, `inn_in_reach` then tests the range. Near inn outside the home range, farther one inside: EatScorer names none, sleep and recover name the farther one. No refusal is read.
4. **Ticket 20261214 (shown).** With the near inn refused for a bed, closed, or outside the home range, SleepScorer and RecoverScorer both name the farther inn; control: the near one. Done by #1407.
5. **Ticket 20261226 (run).** `tests/mechanic_scenarios/test_a_body_buys_better_gear.py`: 9 passed, two kinds; refused at the nearer of two shops it buys at the farther.
6. **Only one known place (shown).** With shop 20006 refused and nothing else known, the earn step closes and `_nearest_known_settlement_place` still gives (62,23). In the dark the search is closed.
7. **The joint refusal (read).** `TRADE_OR_WORK` is written only when a building neither buys nor hires. A shop that hires but has no coin is "not refused", so a seller comes back; one refusal bars both.
8. **Loading (read).** `checkpoint_fields` turns the old single tick into `TRADE_OR_WORK`; the member must stay. A tuple is returned as it is.
9. **Order in the tick (read).** `KnownPlacesPhase` and the arrival read the same committed state; the door is judged every tick, the arrival only when the brain is due, and the first refusal tick is kept.
10. **Other causes, not this batch:** urban_political seed 42 body 19 (own ticket, TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL); frontier_extended seed 42 body 13 stood on an agreed task (no fault shown, rpg-designer).
11. **Found by the design check and read again in the code:** a successful sale or meal ends its task (`pipeline_phases/actions._survival_action_ends`); `known_sale_place` and `known_work_place` do not test the holder; `_can_pay_shift` reads `global_resources`, which `WorkerPacket` does not declare.
