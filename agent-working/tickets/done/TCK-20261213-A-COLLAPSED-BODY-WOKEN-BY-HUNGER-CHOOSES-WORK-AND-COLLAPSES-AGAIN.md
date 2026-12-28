---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN
phase: done
date: 2026-12-13
tags: []
---

# TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN

## Title
A collapsed body woken by hunger chooses work and collapses again until it dies

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src 20-80; layers 2

## Request Summary
Seen in the orc nap re-run (orc_nap_v1, 2026-12-13, crowded_frontier head 063d9d105 s46, orc #35). It collapsed at sleep debt 100. Every 30 ticks the hunger/hit check woke it at debt 97, just under the collapse line of 98. It chose WORK and collapsed again. Its hp went from 59 to 30 and it died.
By reading, main has the same wake rule: the scheduler wakes a collapsed sleeper on pressing hunger every 10 ticks, and only debt >= 98 forces the collapse again (`tactical.py:233`). Divergence 2.267 limit 2 already names the collapse / unfinished-shift loop as "as before". There was no ticket for it.
orc_nap_v3 (2026-12-14, head 91f09c1e4) saw orc #36 on crowded s44 with 5 collapse sleeps of 8-16 ticks, each ended by the hunger/hit interruption at debt about 98; its hp went 76 -> 5 (lane A's reading, not traced).

## Scope
1. Measure, per kind, how often a body woken from a collapse picks a non-food, non-rest action, and how many die in that loop.
2. A body woken from a collapse decides with the brain (no new reflex): find why WORK outscores food or rest at debt 97 with pressing hunger, and fix that scoring or the candidate set on data.

## Out of Scope
- The collapse and wake lines themselves (owner design values, 12-12 cognition rules).
- The rest-loop fix in TCK-20261117.

## Acceptance Criteria
- A test of a body woken from a collapse at debt 97 with pressing hunger that does not choose WORK when food or rest is reachable.
- A test: hunger wakes a sleeper with no reachable food (owner decision #1093 7685488528).
- A test: a body woken above the collapse line (owner decision #1093 7685488528).
- The measure in scope 1 before and after.
- Divergence 2.267 limit 2 updated in the same change.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261011-HUNGER-WAKES-A-SLEEPER
- TCK-20261029-A-BROKE-HUNGRY-SUBJECT-NEVER-EARNS-SO-THE-FREE-MEAL-CANNOT-GO (paid work for a hungry subject)

## Related Docs
- docs/guidelines/intentional_divergences.md (2.115, 2.151, 2.267)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None. Rows: /mnt/data2/rpg-measure/day-night/orc_nap_v1/report_s46.out (local evidence).

## Related Code Areas
- src/engine/tactical.py (collapse line), the wake scheduler, work and food scorers

## Assumptions / Open Questions
- Code read by rpg-implementer-2 (2026-12-13, at 063d9d105, nothing run; draft in the main checkout at `.claude/handover/drafts/rpg-implementer-2-collapse-wake/investigation.md`):
  - The cycle is 30 ticks asleep, then 200 on a shift, not a collapse every 30 ticks.
  - The body is woken at `scheduler.py:75-85`, and it is re-collapsed until debt < 98 (`tactical.py:233`).
  - At the wake nothing is scored. The project is hunger, so rest-in-place is not offered, and arriving at a hiring building gives WORK (`building_arrival.py:56-66`): the 2.151 paid-work path.
  - `shift_takeable` has no sleep-debt term, and a held shift runs no brain, so a shift started at debt 97 cannot end below 98.
- Open: a wage of 6 covers a meal of 5, yet no meal follows any shift. Settling it needs a read-only spy on s46 (purse, workplace id, known inns).

## Durable state, lifecycle and clocks
No new durable state expected.

## Problem
A collapsed, starving body is woken just under the collapse line, picks work, and collapses again until it dies.

## Approach
Measure, then fix the decision on data; no new reflex.

## Revert Path
Revert the one commit.

## Implementation Notes
**2026-12-28: takes in TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED** (closed). Same moment (hunger wakes a tired body, what does it choose), and that ticket already carries the test "hunger wakes a sleeper with no reachable food". The rule once planned (`HUNGER_WAKE`, `held_for`) was never built, and the score numbers predate the scored brain. Carry over: The mirror case: sleep beats a takeable earn step at hunger 95+ with no bed. Make it a test row. Check that settles it: a staged scene on current main.

- Closed with TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD: no code of its own. The body kept taking shifts with the wage of the last one in hand, because a known workplace counted as a way to food whatever coin it held. That is the open question above (a wage of 6 covers a meal of 5, yet no meal followed).
- The mirror case taken in from TCK-20261030 is held by `test_a_collapsed_body_with_no_way_to_food_sleeps_on`; a sleeper with a way to earn gets up and works, as the new scene shows.
- Not done: the count per kind of scope 1. The daily batch records no action after a waking; it does count collapses.
- Accepted: a shift taken near the collapse line runs to its end and is paid, and the body may collapse after it.

## Test Summary
- `tests/mechanic_scenarios/test_an_exhausted_hungry_body_eats_between_its_shifts.py` (queued check q1003): human and goblin, asleep from a collapse, hunger 90, no coin. Each works, is paid, eats at the inn and sleeps before it works again. With no inn in the world it works one shift and not another.

## Files Changed
- `tests/mechanic_scenarios/test_an_exhausted_hungry_body_eats_between_its_shifts.py` (new)
- `docs/guidelines/intentional_divergences.md` (2.267, limit 2)

## Completion Summary
The loop is gone. The cause was the rule repaired by the hunger ticket, so this one closes with a scene and no change of its own.
