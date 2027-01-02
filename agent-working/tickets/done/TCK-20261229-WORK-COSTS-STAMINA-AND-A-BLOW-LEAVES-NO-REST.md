---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST

## Title
Work costs stamina, and no stamina comes back during a blow's recovery

## Status
DONE PROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 10; src 20-60; layers 2

## Request Summary
Harvest and work cost no stamina today, and stamina returns between two blows. The last group of the common action record. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
1. Heavy harvest and the paid shift cost 0.2 stamina a tick; every other row costs 0.
2. No stamina comes back while the readiness bar is not full: the whole time between two blows or skills. Asked before the rate, so that holding a place does not get round it.
3. The stamina that comes back a tick (2, and 8 at rest) is a value in content.

## Out of Scope
The price of running and of a blow.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: the effect is there only after the last tick, and a hard hit before it stops the action.
- Every length, price, limit and attribute is a value of the action's row; changing the row alone changes the game, and a wrong value stops the load.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.
- The daily worlds on main show how often bodies rest and what they bring in; the PR body names it in its Watch line (#1093 8024911069: no full-world run before the merge).

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first), and its other groups
- TCK-20261228-RUNNING-COSTS-BREATH

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST/

## Related Code Areas
The stamina count of the tick; the action rows.

## Assumptions / Open Questions
Prices from the owner's page (harvest 0.2 a tick) are first values. Design questions answered by rpg-designer on 2027-01-01 (plan.md). Until eating and gear have left the bar, a body also gets nothing back for some ticks after a meal; accepted.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Hard work never tires a body, and a long fight tires it too little.

## Approach
Values in rows that exist, and one condition where stamina is counted.

## Revert Path
Revert the PR.

## Implementation Notes
Steps 1 (work has a price), 2 (no return between blows) and 3 (scenes) are written.

- Step 2: `stamina_comes_back` (`src/engine/action_apply.py`), beside `costs_stamina`, asked before the rate. None while a priced action runs; else the bar counts unless the running action's row is `bar: waits` (rpg-planner's ruling: light rows do not count the bar). The swing is a running action whose row is `bar: fills`, so the bar counts. The bar is read after what the tick takes, so the tick a blow starts gives nothing. Named value `stamina_between_blows` (`none` or `returns`) in `combat/blow_settings.yaml`. Divergence 2.367.
- `action_checks.py` is bound under `resource_harvesting` in the mechanism registry; the unbound-file pin is 303 again.
- The red unit row was written before the change but not run red: unit folders run only as a queued job.
- Older unit tests that counted stamina over ticks with an empty bar now stage a full bar: `test_out_of_breath` (the win-back case) and `test_walking_clock` (the weak walker). Reason: nothing comes back while the bar is short.
- Older scenes that count one tick's stamina (`test_act_proposal_effects_once...`, `test_xp_without_a_level...`): 2 more is gone, because an act, also a refused swing, empties the bar and nothing comes back on that tick. Expectations moved; they passed in q1588.
- Three scenes were red after step 2, now green. `test_a_walker_takes_clearly_fewer_blows...`: asks about the swing, so both runs are staged with `stamina_between_blows: returns` (new helper `stamina_returns_between_blows` in `tests/helpers/swing.py`). `test_navigation_target_tracks...[the_human_chases]`: same helper, human only. Checked in q1588: without it the chaser is over `MAX_BODY_GAP` at tick 49 only (gap 4, stamina 14, its target 1 tile from the quarry, so no old position); with it the gap there is 2 (stamina 17) and no pursuit tick is over the limit. Both stamina values are low; the margin is small. The worst target distance on any pursuit tick without the return was 5, on a tick where the body gap was within the limit; not read further.
- `test_invariant_no_adjacency_episode...`: the test's copy of the scheduler was wrong. Body 17 decided at tick 117 and was mid-swing at 119 and 120; a body that cannot break off its action is not woken, and the copy looked only at the task payload. It now skips such a body too.
- The hard-hit scene (`test_hard_work_costs_stamina`) now reads the tick the blow lands, as the gathering scene does: a tick later the hit body has chosen again.
- The spider with reach 4 was red before this change and is mended on another branch.
- Finding: walking with a short bar is now paid and not won back (a weak wolf that walked 100 ticks from an empty bar ended at 30, not 50 or more). Chapter 01 and 2.367 say so.

- Heavy harvest and paid shift 0.2 a tick. The return of 2 and 8 a tick is in `actions/action_settings.yaml`. The saved fields `regen_rate` and `rest_regen_rate` of the stamina component stay and are no longer read.
- Load checks in the new `src/content/action_checks.py` (the action-row checks moved out of `repository.py`, which passed 1,000 lines). The compactor's limit has one home, `SMALLEST_KEPT_STAMINA_DELTA`; its tuning-literal row moved with `renamed_from`.
- `ATTACK_COST`, `HARVEST_COST`, `drain_attack` and `drain_harvest` are removed; a search found no caller outside their own tests.
- Older tests whose number or expectation moved: `test_body_actions` (a running heavy harvest now stages its price each tick); `test_rpg_depth` (the two removed constants are replaced by the content values); `test_the_game_follows_a_changed_action_row` (its price-free control sets the price to 0 itself); the unbound-file pin (unchanged again, see above).
- Review repairs: a sleeping body gets its stamina back (`stamina_comes_back` also takes `is_asleep`; SLEEP takes the whole bar at every execution). A price on a strike row and a stamina return rate of 0 are refused at load. New tests: `test_a_sleeper_gets_its_stamina_back`; in `test_stamina_return` a sleeper row and the shipped price through the aggressive compactor; in `test_action_rows` strike price, zero rates, wrong `stamina_between_blows`. Changed in `test_hard_work_costs_stamina`: exact stop price and return after it, a real fight then a shift, idle control from the full body. Texts: cost.md, ch01, ch02, attributes_and_classes.md, 2.367.
- Watch / Wrong if: after a day of work bodies rest a little more, a long fight slows its fighters, and the daily worlds on main show how often bodies rest and what they bring in. Wrong if towns stop working, bodies starve beside paid work, or a body that never fought does not get its breath back.
- SimQ coverage: no new event; SimQ does not see stamina that did not come back.

## Test Summary
On 520967bf4f (main with #1548 in), later commits change only tickets:
- q1626, all scenes, architecture, static, mypy: mypy 0; "1895 passed, 1 xfailed, 1 xpassed, 3 warnings".
- q1627, units and tools: "12782 passed, 4 skipped, 3 warnings".
Before that merge: q1603 (integration, simulation quality): 2,648 passed, 1 failed, the known bravery test (TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE). q1609 (scenes): 1,213 passed, mypy 0.
Online on b2eadb5ef3 one unit test failed: `test_apply_plan_builder_grouping` (a folder the host round had left out). Its body that should get stamina back had an empty bar; it now has a full one, like the other tests staged this way.

## Files Changed
- tests/unit/domains/optimization/test_apply_plan_builder.py
- data/content/actions/action_rows.yaml
- data/content/actions/action_settings.yaml
- data/content/combat/blow_settings.yaml
- docs/core/attributes_and_classes.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/world_rules/foundations/cost.md
- registries/mechanisms.yaml
- src/content/action_checks.py
- src/content/action_schema.py
- src/content/repository.py
- src/content/settings_schema.py
- src/core/state.py
- src/core/update_models/combat.py
- src/engine/action_apply.py
- src/engine/apply.py
- src/engine/compactor.py
- src/engine/rpg_depth.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/helpers/swing.py
- tests/mechanic_scenarios/test_a_blow_lands_at_the_end_of_its_swing_through_kernel.py
- tests/mechanic_scenarios/test_a_fight_leaves_no_rest_between_blows.py
- tests/mechanic_scenarios/test_a_sleeper_gets_its_stamina_back.py
- tests/mechanic_scenarios/test_act_proposal_effects_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py
- tests/mechanic_scenarios/test_hard_work_costs_stamina.py
- tests/mechanic_scenarios/test_the_game_follows_a_changed_action_row.py
- tests/mechanic_scenarios/test_xp_without_a_level_does_not_refill_through_the_real_tick.py
- tests/unit/content/test_action_rows.py
- tests/unit/core/test_rpg_depth.py
- tests/unit/engine/test_body_actions.py
- tests/unit/engine/test_out_of_breath.py
- tests/unit/engine/test_stamina_return.py
- tests/unit/engine/test_walking_clock.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/world/test_work_shift_pays_a_wage_from_the_inns_purse.py
- tools/test_architecture/slow_known_reds.yaml

## Completion Summary
Heavy harvest and the paid shift cost 0.2 stamina a tick and give none back while they run; no stamina comes back while the readiness bar fills, except for a sleeper. Prices and return rates are values in data, checked at load. Divergence 2.367; Bible chapters 01 and 02. Two saved rate fields lost their reader: TCK-20270102-TWO-SAVED-STAMINA-RATES-ARE-READ-BY-NOBODY. Fresh review: a sleeper got nothing back, mended with a scene. Design check on the finished code: FIT_WITH_NOTES.
