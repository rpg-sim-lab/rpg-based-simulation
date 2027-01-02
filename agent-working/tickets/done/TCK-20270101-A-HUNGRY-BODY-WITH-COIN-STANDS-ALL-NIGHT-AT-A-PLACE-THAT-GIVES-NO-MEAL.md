---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL
phase: done
date: 2027-01-01
tags: []
---

# TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL

## Title
A search for food that cannot go on now ends, and the body does the next thing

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
files 4; src 20-80; layers 2

## Request Summary
A hungry body with coin that knows no inn walks at dusk to the nearest known town building, a shop, and stands there until morning. rpg-designer judged it a real fault on 2027-01-01, with its own ticket, and gives the rule when it is this ticket's turn.

## Scope
1. Show on a trace why the body stays: that it waits for light is read in the source, not seen.
   If the trace shows another cause, stop and ask rpg-designer.
2. Build rpg-designer's rule (2027-01-01, read on main after #1539, nothing run): **a search that cannot go on now is no way, so the body does what else it would do at that hour, and searches on when it can see.**
   1. A search closed for darkness ends its leg and its hold. With no open step the hunger goal offers nothing and keeps no project alive; sleep, rest and the others bid as always. At dusk the body looks for a bed or a resting tile, never a door tile.
   2. At first light the search opens again by itself, by the same test as today.
   3. Starving stays as it is: from the night line a body that can still perceive food in the dark searches at its short reach; one that is blind in the dark does not. No new line, and no better sight in a town (#1093 7651419538).
   4. A place helps only with what the body lacks. For a body that can already pay for a meal, `_can_help_now` is true only for a place that serves a meal or whose sign it has not read; no sale and no shift helps it.
   5. The look at a known town stays, as a look: standing there without seeing an inn, that cell is searched and the next unswept cell is the target.

## Out of Scope
A visit that the place refuses (TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE). Asking somebody the way (TCK-20261228-ONE-BODY-TELLS-ANOTHER-OF-ONE-PLACE-FACE-TO-FACE). No new record, no new number.

## Acceptance Criteria
- [x] The cause is shown on a trace before the change.
- [x] rpg-designer's rule is written in the Bible.
- [x] Real kernel, human and orc, coin in hand, a shop known and no inn, start at dusk: never more than 100 ticks awake on one tile for hunger, sleeps or rests away from the door, finds the inn in the morning and eats. Control 1: the same start in the morning. Control 2: a goblin, which sees at night, searches on (rpg-designer, 2027-01-02).
- [x] Unit: a body that can pay takes one look at a town through any place it knows there (rpg-designer, 2027-01-02; replaces "does not choose a shop for food").
- [ ] After the merge (stays open until then), in the daily world report: long stands on hunger at night. Wrong if more bodies starve because they now sleep hungry.

## Related Tickets
- TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE (found on the way; changes the first step of the same search)
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT (a starving body may search at night; check why it did not help here)
- overlap scan: 2 hits, none duplicate (one is about wild bodies with two needs, one about selling goods)

## Related Docs
docs/mechanics/04_strategic_cognition.md (known places, the food search)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE/investigation.md

## Related Code Areas
`src/ai/goals/opening_steps.py` (the search step and its first target), `src/engine/search_cells.py`

## Assumptions / Open Questions
The waiting for light is read, not seen. rpg-designer also reads that spare goods make a shop "helpful" to a body with 284 coin; not run.

## Durable state, lifecycle and clocks
None expected.

## Problem
Daily run 52855949012, urban_political seed 42, body 19, 284 coin, no food place known. At tick 4,186 (dusk) its food search sends it to the shop at (10,14). It stands there until tick 5,002, about 800 ticks. It sleeps, goes to the guild hall, finds an inn and eats at tick 6,142; its health is down to 63.

## Approach
First the trace, then the rule.

## Revert Path
Revert the pull request.

## Implementation Notes

- Decided: the dark end is the second way of `hunger_way_closed` (the search target, `search_probe` asked as the search step asks, now one function `food_search_probe`), ended `ABANDONED` / `PLACE_GONE`. `_can_help_now`: a body that can pay is helped only by a place that serves a meal, or whose sign it has not read.
- Checked: a walk to a remembered inn goes on in the dark and the body eats in the night (scene row).
- Seen failing before the change: human and orc stood 975 ticks. With it, longest stand for hunger 20 (human) and 16 (orc), rest away from the shop at (14,7), 2 wakings each in the night, health 88 by morning, meal at world time 3399. Without it: health 88 by morning, meal at about 4000 with health 71. Hunger is 100 at morning in the new run.
- Tried: counting every awake stand. The body sleeps (40 debt is soon slept off), wakes in the night with no goal at all and stands 324 ticks until sleep bids again: the gap rpg-designer named on 2027-01-02. The scene counts stands under a hunger goal, as the acceptance says. Also seen: at dusk, after the search ended, the gear goal walked the body to the shop before it rested.
- Changed old tests: `test_at_dawn_the_probe_passes_...` is now `test_a_search_closed_for_darkness_ends_its_project_and_is_open_again_at_dawn` (rule of 2027-01-01, replaces "held on its project", 2026-12-09 (b)); `test_a_place_that_refused_the_body_is_no_first_step` uses a broke body (rule 4: a sale helps only a body that lacks the price of a meal).
- Changed old tests (second pass, same rule of 2027-01-01 that ends a search closed for darkness): the seven rows of `test_project_lookup_live_record_first.py` about a running search staged their scene at midnight; the scene is now in daylight, no assertion changed (two duplicate import lines and a missing blank fixed with it). `test_project_end_sites.py` lists `ai/goals/live_record_route.py` as a caller of `end_record`.
- Docs written after the build: Bible ch04, divergences 2.375 to 2.378, STRAT-386 to 389.
- Decided (rpg-designer, 2027-01-02, after review): "A body that can pay and knows no place that serves meals takes one look at a town it knows through any place there, if that town has not refused it, with or without goods to sell. The look is over when that cell is searched. This look comes before the blind search of unswept cells; with several such towns the nearest goes first. The cell's ordinary searched mark keeps the body from going back; no new record. When the mark has faded it may look again." Built as: every known place in a town helps such a body unless the place refused it (`_can_help_now`). This replaces rule 4 of 2027-01-01 for the look ("only a place that serves a meal or whose sign is unread").
- Measured (scene, human with 284 coin, forest by day, shop 70 tiles off): the walk to town starts at tick 80 after 3 forest cells (`search_look_wait_cells`), meal at tick 220, with goods and without. `look_open` is unchanged.
- Decided (rpg-designer, 2027-01-02, after review): a search also ends when the SEARCH step says `SEARCHED_OUT` (`hunger_way_closed` asks the step itself, and only for a body whose current step is the search). It opens again when a mark has faded or a food place is learned. A step closed for another reason is left as it is.
- Seen (scene, small world without an inn): last cell at tick 90; then the only bids are hunger (no open step), social 10.0 and fatigue 7.4, none with a target, so the body stands on its tile with no goal until sleep bids (by tick 450).
- Found, not built: a search under way whose step closes `NO_SEARCHABLE_FOOD` is not ended either (same shape). Read, not run: I found no way for it to begin under a running search, and did not prove there is none.
- Changed old tests (rule of 2027-01-02, the look): the row "can pay, spare goods, a shop that sells is no first step" of `test_the_choice_of_a_place.py` is turned round; `test_a_shop_that_buys_helps_only_a_body_that_lacks_the_price_of_a_meal` is now `test_a_body_that_can_pay_takes_a_look_through_any_place_it_knows`.
- Moved pins: none measured (no world report or measurement run on this host).

## Test Summary
- Real kernel: `test_a_search_in_the_dark_ends_and_the_body_sleeps.py` (human and orc; controls morning, goblin that sees at night, known inn) and `test_a_paying_body_looks_at_a_town_and_a_searched_out_search_ends.py` (a shop 70 tiles off; a small world without an inn).
- Units: `test_hunger_way_closed.py`, rows in `test_opening_steps.py`, `test_search_step.py`, `test_the_choice_of_a_place.py`.
- Wide runs of the six tickets together (fast set). On c1e25be5c: units 17,401 passed, integration 1,429, arena and regression 409. On f58c0b3bf, after the review changes: mechanic scenes 1,178 passed; units of the brain, engine, observability and tools 9,390; tests of the tools 9,967; API, docs and architecture 1,389.
- What failed there: five arena tests, the 5k run and the bravery quartile, all known failures on main (rpg-planner owns them); one worker-sandbox test expects its folder under /tmp and passes there.

## Files Changed
- docs/guidelines/intentional_divergences.md
- docs/mechanics/04_strategic_cognition.md
- docs/parity_ledger/strategic_cognition.yaml
- src/ai/goals/live_record_route.py
- src/ai/goals/opening_steps.py
- src/systems/strategic_systems/intelligence.py
- tests/mechanic_scenarios/test_a_finished_goal_is_followed_in_the_kernel.py
- tests/mechanic_scenarios/test_a_paying_body_looks_at_a_town_and_a_searched_out_search_ends.py
- tests/mechanic_scenarios/test_a_search_in_the_dark_ends_and_the_body_sleeps.py
- tests/unit/ai/test_hunger_way_closed.py
- tests/unit/ai/test_opening_steps.py
- tests/unit/ai/test_search_step.py
- tests/unit/engine/test_the_choice_of_a_place.py
- tests/unit/strategic/test_project_end_sites.py
- tests/unit/strategic/test_project_lookup_live_record_first.py

## Completion Summary
A search for food ends when the body cannot see to search or has searched every cell, and opens again by itself (light, a faded mark, a food place learned). In the night scene a human and an orc stood awake 950 to 975 ticks at a door; now the longest stand under the hunger goal is 20, they sleep, and eat at world time 3,399 instead of about 4,000. A body that can pay and knows no place with meals looks once at a town through any place it knows there: shop 70 tiles off, three nearer cells first, meal at tick 220.

Changed from the acceptance list: a shop is again worth a look for a body that can pay (rpg-designer, 2027-01-02). Known gap: hungry in the dark and not tired, or with everything searched, the body stands without a goal until sleep bids. The daily world report after the merge is watched by rpg-planner-ubuntu.
