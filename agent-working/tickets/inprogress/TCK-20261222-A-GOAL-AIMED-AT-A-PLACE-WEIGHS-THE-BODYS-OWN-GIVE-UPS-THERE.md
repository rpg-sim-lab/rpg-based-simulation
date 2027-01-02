---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE
phase: open
date: 2026-12-22
tags: [cognition]
---

# TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE

## Title
A goal aimed at a place weighs the body's own give-ups there

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 8; src 51-150; layers 2

## Request Summary
Found by the reading task of TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES. A body remembers that it gave up on a place, and that memory stops it from walking there again too soon. It does not lower the score of the goal that wants the place. So the goal can win again at the next decision, and lower goals are shut out while the body stands still.

The design is ruled (rpg-designer, 2026-12-22, by reading on d4b3f3b4c, relayed by rpg-planner). BLOCKED: the guild fix lands first, and this is a behaviour change that needs its own landing window.

## Scope
rpg-designer's ruling, 2026-12-22:
1. Reuse the walk's question. Goal choice asks `destination_suppressed`; `due_reason` decides when a place is open again. No second rule.
2. It closes the PLACE, not the want.
   - A scorer with several places takes the next one.
   - A need with no other place keeps its value and reports no open step. Hunger is never set to 0.
   - A plain want with no other place scores 0.
3. OCCUPIED records are left out: they are a 10-tick wait, not a failure.
4. The current project is compared at its closed value. Dropping only the candidate would leave the join holding at its stored 26 + 9, because ch04 keeps a stored score.
5. The worst case, a wall, is tested: a static-only record comes due only once the body is more than 5 tiles from where it gave up.
6. The memory fades. The short rule for one more try stays, and a longer one is added: after `access_giveup_limit` (4) real give-ups at one place for one purpose, the place is closed to goal choice for a window held in data (start at 600, as `place_recheck_ticks`), then tried again. Moving away does not reopen it. A severe need that the place serves does.
7. That count runs across projects; today it restarts with each project. It is probably a new durable count, so the plan needs the design-fit review.
8. Fixed places only. Goals aimed at a creature keep their own end rules. Existing delays do not change.

2027-01-02: rpg-designer's design part C dropped points 6 and 7 until a run shows the need. It did the same day: 7 returns to the walled hall in 1,000 ticks. So they are built, on the existing count of the record (plan step 3), with no new field.

## Out of Scope
- The utilities of the guild join and the guild visit (their own ticket).
- How the walker goes around obstacles, and why particular tiles are given up on (TCK-20261121-TWO-ANCHOR-TILES-ARE-GIVEN-UP-ON-BY-MANY-SUBJECTS-FOR-THOUSANDS-OF-TICKS).

## Acceptance Criteria
- Kernel scenario, the wall: a body whose guild hall is walled off gives up on it and then takes a goal it can act on (a quest visit to a reachable town hall), also when it has not moved more than 5 tiles.
- The strict xfail "a hero whose hall cannot be reached still visits", left by the guild fix, is removed and passes. The limits line in ch07 that names it is removed.
- The join does not hold on its stored score: with the join as the CURRENT project and its place closed, another goal can replace it.
- After 4 real give-ups, across projects, the place stays closed for the window (600 ticks, in data) even when the body moves away; after it the goal can win again.
- A severe need served at the place reopens it.
- OCCUPIED records neither close a place to goal choice nor count toward the 4.
- A scorer with a second place turns to it. A need with no other place keeps its value and reports no open step. A plain want with no other place scores 0.
- The same rule holds for one goal that is not a guild goal, through the same code path.
- A body with no give-up record scores exactly as before. Goals aimed at a creature do not change here (the hunt and the chase ask the same record through TCK-20270102-A-HUNT-THAT-CANNOT-REACH-ITS-PREY-ENDS).
- No scorer reads the world's true reachability.

## Related Tickets
- TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES (found there)
- TCK-20261117-A-SUBJECT-RE-CHOOSES-THE-TARGET-IT-JUST-GAVE-UP-ON (the give-up memory, divergence 2.220)
- TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON (when a place is due again)

## Related Docs
- docs/mechanics/04_strategic_cognition.md (a way-round give-up is remembered as a navigation experience)
- docs/guidelines/intentional_divergences.md (2.213, 2.220)
- docs/plans/systemic_world/experience_memory_design.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/strategy/destination_suppression.py, src/strategy/experience_due.py
- src/ai/goals/ (no scorer there reads a give-up record or an experience)
- src/systems/strategic_systems/intelligence.py, src/systems/strategic_systems/blocker_lifecycle.py (`giveup_project_end_update`)

## Assumptions / Open Questions
1. For the plan: the record is kept per place AND purpose, and the purpose comes from the current project. A scorer runs before there is one, so the plan must say which purpose it asks about.
2. For the plan: where the count across projects lives, how it is bounded, and when it ends (`navigation_experience_cap` is 8 records today).
3. A rule for all goals aimed at a fixed place moves many runs. It needs a full behaviour kit.

## Durable state, lifecycle and clocks
The navigation experience exists, is hashed and is checkpointed. New: probably a count of real give-ups per place and purpose that outlives a project, and the tick its closed window ends. The plan gives its typed model, location, lifecycle, checkpoint fields and inspection view, and goes to the design-fit review (docs/guides/delivery_process.md).

## Problem
`destination_suppressed` is asked before a walk target is written, not when a goal is scored. After repeated give-ups the project ends (`giveup_project_end_update`), and the next decision can choose the same goal, with a new project whose count starts at zero.

Seen by reading only. No run has shown it for a guild hall. In the shipped worlds a static check found no hall that cannot be reached: 10 worlds have eligible bodies, and over seeds 42 to 46 all 155 body and hall pairs, and all 155 body and town hall pairs, are connected and are walked by the real movement code with the body alone in the world. No open tile of any shipped world is cut off from its hall. The check does not cover other bodies in the way, or walls and buildings that appear during a run.

## Approach
Per the ruling in Scope. Lands after the guild fix.

## Revert Path
Revert the fix commit; no data migration is expected.

## Implementation Notes

### Run 4 (2027-01-03): a starving body ranks a given-up place last

Decided: at the starving line, while any other food way is open (inn, forage, scavenge, hunt, sale, shift), hunger's choices pass over every place it remembers a hunger give-up at, REVIEWED records included. With no other, it is tried again as before. One function (`opening_steps.hunger_ranked_body`, a read copy, no new field), read by the steps, the inn choice and `repoint_off_given_up_place`.

Scene before the fix: the starving body stayed on the walled thicket for three give-ups (to tick 160) with the open one known. After: one give-up, turns at tick 80.

Tried and failed: dropping only the EAT mark changed nothing, because the severe need marks the record REVIEWED, which refuses nothing; the accepted walk target (the latch) also has to be dropped in the copy.

Known limit: a perceived prey counts as another way even when it cannot be reached (the hunt ticket is not built).

Changed old tests: none. Moved pins: none in the tests that ran. Left to do: docs (the planner's).

### Run 3 (2027-01-02): hunger's steps

Decided:
- Forage, scavenge, settlement, remembered game, shop, work (also the threatened-work test of the SEARCH blocker), search cell and inn ask `opening_steps.closed_to_hunger`. The hunt does not; the leg home of a body outside its range does not either. With no step, hunger keeps its value and reports no open step.
- A hunger project on a closed place moves by run 1's `repoint_off_given_up_place`, not the blocker route. The SEARCH blocker no longer holds for a project whose place is closed, so the re-point can reach the search.
- A thicket or carcass served no need (`need_services_at` reads buildings only), so a starving body could not try it again. The filing now adds EAT where the body remembers food showing within one tile (`navigation_experience_step._needs_served`), on the existing field. `movement.py` is untouched.
- `true_ways_in_reach` (observer record only) also forgets give-ups, as it already forgot refusals.
- A search whose every cell is closed or swept reports `SEARCHED_OUT`.

Tried and failed: the first starving scene passed without the EAT mark (the body walked back before the fourth give-up); it now asserts a try inside the closed window. The EAT mark first read the store directly and the one-reader guard failed; it uses `known_places_of`.

Controls: with `closed_to_hunger` switched off the walled scene fails (no meal in 700 ticks); without the EAT mark the starving scene fails. The no-record control compares steps and hunger bids with `given_up` patched out on a compiled world; it is not a run of 3a15b9543.

Changed old tests: none. Moved pins: none in the tests that ran.

Left to do: plan steps 1, 2, 4, 5, 6; no direct unit test for the scavenge, settlement, remembered game, shop, work and search cell filters; the world comparison (the planner's) and ms per tick.

Open findings: one non-strict xfail passed in the scenarios. The content tests rewrite `docs/mechanics/content_usage_matrix.md`; restored. Docs are the planner's: 2.220 and ch04 also need the EAT mark.

### Run 2 (2027-01-02): the long closing

Decided:
- The count (`project_giveups`, no new field) runs on across projects. It starts again at 1 when the last filing there is `closed_place_ticks` (600, data) old or more; this one rule also covers a served window.
- At `access_giveup_limit` real give-ups the record is due after `closed_place_ticks`, also for a wall; a change of approach does not make it due; a severe need the place serves does (`experience_due.closed_after_failures`).
- Strength no longer asks (ruling point 8). This replaces the run 1 line about a teacher's position below.

Measured in the walled-hall kernel scene: join taken up at ticks 10, 110, 210, 310; the fourth give-up at 369 (window ends 969); next take-up at 1350. The body sleeps from 869 to about 1320, so the first try after the window is late. The test asks for a try after the window, not within a bound.

Tried and failed: a test bound of 200 ticks after the window (the sleep above).

Known limit: an OCCUPIED filing at a closed place (possible only after a severe need reopened it) replaces the record with a 10-tick wait; the count is kept.

Changed old tests, each by the plan step 3 rule that the count runs on across projects and starts again when it is `closed_place_ticks` old:
- `test_navigation_experience_step.py`: `test_a_new_project_restarts_the_project_give_up_count_but_not_the_cycle` is replaced by `test_the_count_of_give_ups_runs_on_across_projects_and_the_fourth_closes_the_place_for_the_long_window`; in `test_an_occupied_filing_keeps_project_giveups_unchanged_...` another project now carries 3, not 0; `test_six_occupied_give_ups_in_one_project_...` is renamed `..._at_one_place_...`.
- `test_giveup_filing.py`: the fourth give-up is at tick 1100, not 1500; `..._the_count_restarts_under_b` is now `..._the_count_runs_on_under_b` (3, not 1); `test_a_re_formed_project_restarts_the_count_and_a_new_project_does_not_end_at_once` is replaced by `test_a_later_project_at_a_closed_place_carries_the_count_until_the_window_is_served`.
- `test_navigation_experience_settings.py`: seven values, not six.
- `test_guild_join_through_kernel.py`: `test_a_hall_given_up_on_is_seldom_gone_back_to` (limit of 2 returns) is replaced by `test_a_hall_given_up_on_four_times_is_left_for_the_long_window_and_then_tried_again` (the limit was the trigger for building the closing, not the target).

Tests added (`tests/unit/ai/test_given_up_places.py`): `given_up` (pending, due, OCCUPIED, reviewed, another purpose), `repoint_off_given_up_place` (goes to the other place; leaves creature steps, errands and fights alone), a harvest taking the second node, a bed given up on. Run 1's "no test yet" items are closed.

Left to do: hunger's steps, the inn and the SEARCH blocker for a need project on a closed place; plan steps 1, 2, 4, 5, 6; walled thicket scene and the control for proof 7; the frontier_living_world seed 42 state-hash comparison with 3a15b9543 and ms per tick (not run: the worker has no form for measurements on this host). The yaml gained a value, so the catalog fingerprint changed.

Open findings: `test_state_digest_covers_every_field.py` two tests error in fixture setup on the per-test time limit (one of them also alone, in one process; base not run). One non-strict xfail passed in the scenarios (most likely `test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at`). The content tests rewrite `docs/mechanics/content_usage_matrix.md` with rows reordered; the change was restored, not committed.

Moved pins: none in the tests that ran.

### Run 1 (superseded where run 2 says so)

**STOPPED 2027-01-02: the return limit is not met.** In the walled-hall kernel scene the hero takes the join up 7 more times in 1,000 ticks (ticks 10, 110, 210, 310, 410, 510, 610, 710; limit 2). The even 100-tick spacing matches the oscillation review delay: the record comes due and the place is open again, which points 1 to 5 allow (an inference from the spacing; the records were not dumped). Per the rulings, no window was built. The planner or rpg-designer decides on point 6.

Decided:
- `destination_suppression.given_up(entity, pos, tick, kind, modes)`; OCCUPIED left out of pending records and experiences.
- Asked by guild_join, guild visit, harvesting (held and new), town_return, quest, strength (held and new), and sleep and recover at an inn bed (`known_bed(..., goal)`).
- `repoint_off_given_up_place` (not in the plan): a current project whose place is closed goes to the other place its goal names; without it the switch check compares the goal with itself. Combat engage, creature steps and errands are left out.
- `strength` asks about a teacher's position, as plan step 3 lists it, although ruling point 8 says fixed places only.

Tried and failed: points 1 to 5 alone do not meet the return limit.

Left to do: commit 2 (hunger's steps, the inn, and the SEARCH blocker for a need project on a closed place); unit tests for `given_up` and the re-point (neither the re-point nor any non-guild goal has a test yet); walled thicket scene (second half of proof 7); control for proof 7; proof 8 belongs to step 5, not started; state-hash comparison on frontier_living_world and ms per tick (not run).

Moved pins: none seen (no world-pin run). Changed old tests: the strict xfail `test_a_hero_whose_hall_cannot_be_reached_still_visits` passes unchanged and lost its marker (ruling point 2, the place is closed).

## Test Summary
Run 3: tests/unit/ai, strategic, engine, content and tests/architecture: 7,142 passed, 3 skipped, 1 failed (the one-reader guard, fixed, then rerun green with the new tests: 51 passed; the whole set was not rerun). Named mechanic scenarios after the fix: 225 passed, 1 xpassed. mypy no new errors, import contracts 18 kept, code health 0 new.
Run 2: tests/unit/strategic, ai, engine, content and tests/architecture: 7,135 passed, 3 skipped, 2 errors (the digest tests above). The mechanic scenarios named search, hungry, guild, land, rest, curio, hunt: 222 passed, 1 xpassed. mypy no new errors, import contracts 18 kept, code health 0 new.

## Files Changed
src/strategy/destination_suppression.py, src/core/navigation_purpose.py, src/ai/goals/ (scorers, guild_join_scorer, quest_scorer, strength_scorer, ways, live_record_route), tests/mechanic_scenarios/test_guild_join_through_kernel.py. Run 2: src/strategy/experience_due.py, src/systems/strategic_systems/ (navigation_experience_step, blocker_lifecycle docstring), src/content/ (navigation_experience_settings, schema), data/content/strategy/ (two yaml files), tests/unit (given_up_places, giveup_filing, navigation_experience_step, navigation_experience_settings). Run 3: src/ai/goals/ (opening_steps, ways), src/engine/work_shift.py, src/systems/strategic_systems/navigation_experience_step.py, tests/unit/ai/test_hunger_steps_and_given_up_places.py, tests/mechanic_scenarios/test_hungry_body_leaves_a_walled_thicket.py.

## Completion Summary
Not complete.
