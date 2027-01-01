---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL
phase: inprogress
date: 2027-01-01
tags: []
---

# TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL

## Title
A hungry body with coin stands all night at a place that gives no meal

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
- [ ] The cause is shown on a trace before the change.
- [ ] rpg-designer's rule is written in the Bible.
- [ ] Real kernel, human and orc, coin in hand, a shop known and no inn, start at dusk: never more than 100 ticks awake on one tile for hunger, sleeps or rests away from the door, finds the inn in the morning and eats. Control 1: the same start in the morning. Control 2: a goblin, which sees at night, searches on (rpg-designer, 2027-01-02).
- [ ] Unit: a body that can pay and has spare goods does not choose a shop for food.
- [ ] After the merge, in the daily world report: long stands on hunger at night. Wrong if more bodies starve because they now sleep hungry.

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
- Left: Bible ch04, divergences and parity (plan step 3); the daily world report watch; wide tests and world pins (none measured here).

## Test Summary
`tests/mechanic_scenarios/test_a_search_in_the_dark_ends_and_the_body_sleeps.py` (human, orc; controls: morning start, goblin, known inn), unit rows in `test_opening_steps.py`, `test_search_step.py`, `test_the_choice_of_a_place.py`: green.

## Files Changed
- `src/ai/goals/live_record_route.py`, `src/ai/goals/opening_steps.py`, `src/systems/strategic_systems/intelligence.py`
- the test files above, `tests/unit/ai/test_hunger_way_closed.py`

## Completion Summary
