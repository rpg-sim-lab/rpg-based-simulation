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

# Design-fit reply on the finished code (architecture-reviewer, fresh, cf3555a3d, 2027-01-01)

**Verdict: FITS_WITH_NOTES.** The design is built as planned. Notes 1 and 2 are behaviour faults in step 4 and must be fixed before merge; one change in `wait_or_go` cures both. Notes 3 to 6 need not hold the merge.

```
DESIGN-CHECK TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE
Follows: yes, except notes 1 and 2 (the crowd choice is not the body's own choice)
Not in the plan: ai/goals/crowd_route.crowded_out_update (named in run 5); consume_giveup_records takes state (foreseen)
Coupling: none to a kind or faction
```

## Must fix before merge

### 1. Leaving a crowded workplace closes the body's only inn for 600 ticks
- Where: `src/engine/wait_or_go.py`, `leaves_crowd` and `_services`.
- State: a hungry body without coin or goods walks to crowded inn A, which hires and serves meals. It knows one other employer B, 10 tiles off, and no other inn. `leaves_crowd` returns `(WORK, MEAL)` because B stands in for WORK. The body works at B and now has coin. `inn_in_reach` is then None, since A is refused for MEAL; without the refusal it returns A. The search's first step leaves A out too. The body has the price of a meal and no inn to go to until the recheck time is over, although the crowd may be gone long before.
- This is the common case, not a corner: every inn hires for pay (`buildings.yaml`), and a broke body works at one.
- It also makes the "do I reach the meal alive" sum leave out the walk to the meal: `meal_position_after` finds no inn.
- Change: hold against the place only the services this step could use now: MEAL for a body that can pay a meal, otherwise SELL and WORK. Test row: after leaving for work elsewhere and earning, A is still the inn for the meal.

### 2. The walk that is weighed is not the walk the body then takes
- Where: `src/engine/wait_or_go.py`, `leaves_crowd` (`min` over `_others`).
- State: crowded shop A buys and hires. The body has goods and no coin. Inn B, 8 tiles off, offers work; shop C, 100 tiles off, buys. The code weighs the walk to B (shorter than the usual wait) and leaves. The ordinary choice (`opening_steps._earn_then_buy_step`) takes a sale before a shift, so the body sets out for C: the long walk the rule exists to avoid. ch04 says "the nearest other known place ... that its own choice would take", which is then not true.
- Reach: A must both buy and hire, as a shop does while its maintenance is open.
- Change: take the first service, in the order of the ordinary choice (meal; else sale, then shift), that has another place, and weigh the walk to that one. Test row: near work, far sale, so it waits.

## Need not hold the merge

### 3. A crowd refusal can overrule a yes at the door
- Where: `src/engine/known_places.py`, `_known_places_write` (`{**arrival_refusals, **crowd_refusals}`), and `leaves_crowd`.
- State: a body beside the shop, arrived, still holding an unconsumed OCCUPIED record. The door says YES; the crowd answer overwrites it with a refusal and the project ends CROWDED_OUT. Shown on a hand-made state. In play the record is normally consumed on the next pass, so I expect this only when that pass is late (a stunned or frozen body).
- Change: `leaves_crowd` returns `()` when the body has arrived at the place (`has_arrived`).

### 4. The services of hunger are listed three times
- Where: `door_answer._SERVICES_OF_NEED`, `opening_steps._FOOD_SERVICES`, `wait_or_go._services`.
- A fourth service (a BUY row) must be added in each. Change: one public tuple per need beside `RefusalPurpose`, read by all three. `_other_for` also repeats the opening tests of `shop_sale_in_reach` and `work_in_reach`, which is how note 2 came in; one shared function would stop the two from drifting.

### 5. `crowd_route` sits in `ai/goals` because `systems` may not import `engine`
- Direction is allowed: `blocker_lifecycle` importing `src.ai.goals` follows `project_switch_rules` and `work_queue`, and the import-boundary test passes. Nothing to change now; it is an adapter of one function and should stay one.

### 6. `shop_sale.shelves_take_nothing` has no caller
- No test uses it either. Remove it.

## What holds
- One owner per rule: arrival and memory both ask `visit_answers`; `waiting_since` has one definition and two readers; `usable_for_meal` is the one inn test.
- Reads are pure. The project ends through `end_record` in a `StrategicUpdate`; refusals go through the known-places write.
- No new saved field, hash version or random draw. New enum values (`RefusalPurpose`, `ProjectEnd`), one packet field. `observed_tick` changes its meaning for OCCUPIED, as planned.
- No kind or faction is named in the changed source. Building kinds (`shop`, `inn`) and project kinds are, as before.
- Decisions read memory: `wait_or_go` reads no live building, and the gear shop no longer reads the present holder. `nearest_inn` still walks `state.buildings`, as before. The live world is read at the door only.
- The allowlist test that run 5 reports as failing passes at this commit.

## How checked
Notes 1, 2 and 3 were run on small hand-made states, using the helpers of `test_wait_or_go.py`; no simulation. Run and green: `test_true_map_place_lookups_have_an_allowlist.py`, `test_phase18_import_boundaries.py`, `test_wait_or_go.py` (29 rows). The rest is by reading. The scenes and the wide tests were not run. Nothing in the repo was edited.

## What was done with the notes (planner, 2027-01-01)

1, 2 and 3 are fixed in `wait_or_go`, each with a test row that fails on the old code. 6: the function is removed. 4 and 5: no change; the new row of note 2 compares the walk weighed with the body's next choice, so the two cannot drift apart unseen.
