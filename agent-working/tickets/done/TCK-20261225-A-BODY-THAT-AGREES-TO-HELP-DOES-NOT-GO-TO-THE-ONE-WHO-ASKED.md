---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED

## Title
A body that agrees to help does not go to the one who asked

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 8; src 51-150; layers 2

## Request Summary
Found by rpg-designer on 2026-12-25 while reading q640 (source read) and CONFIRMED the same day by q647 (seed 44: 101 agreements, no helper walks to the asker). In q640's seed 44, 103 offers of help produced no band.
- An offer may go to anybody within 15 tiles, or to a trusted body at any distance, and is accepted as soon as the other body is asked.
- A band forms only while the two stand within 10 tiles.
- The accepted agreement is stored only on the asker. The code that makes a member follow its leader looks for it on the member, so the helper agreed and does not know it.
- An accepted offer no longer counts as pending, so the asker asks again.

## Scope
1. CONFIRM FIRST: for each accepted offer in seed 44, with and without #1365, print the distance at acceptance and the smallest distance while the agreement lives. Mostly 10 or more with the change confirms the cause; rows that come within 10 and form no band go to rpg-designer.
2. Confirmed. Ruling by rpg-planner, corrected the same day to world rule SOC-05 (the helper joins the requester's task; no party is sent to the other's position):
   - Both sides know the accepted agreement (one record with two readers, or the same record on both: the design-fit review decides).
   - While an accepted agreement between the two is live, no new offer goes to the same body.
   - The contract goal no longer sends a recruited helper to the asker's position. Contract kinds SOC-05 does not speak of stay as they are.
   - The helper takes on the asker's task and goes where that job is. It ends when the agreement ends or the asker dies. A pressing need or a present danger wins over it.
   - An asker without an active objective: the need that made it ask is the task when that need has a place. When it has none, no offer is made.
   - The band forms once the two are within the existing 10 tiles; that distance is not widened.

## Out of Scope
- Bands for a shared purpose (hunt, journey, guarding): rpg-designer's own design.
- The other help needs and their thresholds.

## Acceptance Criteria
- [x] The confirming counts are in investigation.md with run, seed and commit.
- [x] Real kernel, at least two kinds that can ask for help: a helper 13 tiles away takes on the asker's task, goes where that job is, and is in the band once they are within 10 tiles; without the need no band forms (control).
- [x] No helper's objective targets the asker's position (SOC-05), checked on the final state for two kinds.
- [x] The pair holds one accepted agreement, not many.
- [x] A starving helper with food, or with a known way to food, eats first. (On bare land with no food known it walks on.)
- [x] The asker dies on the way and the helper drops the goal.

## Related Tickets
- TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE (closed with this one)
- TCK-20261225-THE-GUIDE-NEED-ASKS-WHERE-THE-BODY-STANDS-NOT-WHETHER-IT-KNOWS-THE-TARGETS-LAND
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME

- TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE (filed here)

## Related Docs
- docs/simulation/domains/cooperation_contract.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED/ (plan, investigation, test_plan, design_fit_review)

## Related Code Areas
- src/domains/cooperation/

## Assumptions / Open Questions
- It adds a goal, so it needs a design-fit check at plan stage. It comes after scored brain PR 2.

## Durable state, lifecycle and clocks
The helper's copy of the agreement is durable: created at acceptance, ended together with the asker's copy. Both ends must close on death, expiry and completion.

## Problem
A person who agrees to help stays where it is, so a wounded person's call for help brings nobody.

**Confirmed on seed 44, ticks 0 to 270 (rpg-implementer, host run q647):**

| | without the walk to the town centre (#1365) | main before #1365 |
|---|---|---|
| agreements to help | 101, only two pairs repeated | 22, over 12 pairs |
| still 10 tiles or more apart at their closest | 101 | 6 |
| groups formed | 0 | 7 |

In all 101 neither body moves. On main the walk to the town centre brought some of them together by chance.

## Approach
The asker tells the place of its task when it asks; no place, no offer. At acceptance the helper keeps the task, the told place and the end time, and a scored goal `agreed_task` takes it there, never to the asker. Hunger and danger outbid it. It ends on arrival, at its time, or when the helper is told or sees that the asker or the task is gone. One pair holds one agreement. The old rule that copied a leader's goal onto its members is removed.

## Revert Path
Revert the PR that lands it.

## Implementation Notes
2026-12-25: rpg-implementer-ubuntu writes the plan. Two PRs, both after scored brain PR 2: A, the agreement known to both sides, no repeated offer, and the contract goal; B, what is still missing for the helper to do the task, decided on what is seen after A. Tunable numbers in data. Design-fit review before code.

2026-12-27, step 3, first part: the goal `agreed_task` (`src/ai/goals/agreed_task.py`), its end read from the helper's entry, the re-pointing of a moved place, the two bid numbers in the ask settings, chapter 04 section 17 and chapter 07 section 12. Not in this part: `SocialContractGoalScorer`, `apply_leadership_influence`, the trust loss of a dead leader's band, `docs/performance`, the close.

Seen in the scenes: a meal carried in the bag is eaten without a goal of its own, so a starving helper with food takes up the walk on the same goal pass as a fed one. A starving wolf with an empty bag takes up its hunger instead of the walk. A starving human with an empty bag walks on: on the bare land of the scene it takes up no hunger goal even with no agreed task.

2026-12-27, step 3, rest: a `RECRUITMENT` contract spawns no project (`get_project_mapping` returns None; only a LOAN bids as a social contract), and `apply_leadership_influence`, its helper and `coordinate_party_objectives` are removed (approved with the plan). A contract project restored from an old checkpoint still ends by its contract. Left: a comment in `registries/mechanisms.yaml` still names the removed method (rpg-planner's file).

2026-12-27, planner's check: five functions over the health limits split into helpers with no change of behaviour; phase inventory regenerated; the empty `test_party_coordination.py` deleted. `test_a_body_counts_its_own_companions.py` now reads who struck FIRST: a companion that was asked for help walks up and may later land the last blow.

Bravery test, slow lane: on its own seeds 1-24 main gives 1.540 and this branch 1.402 against the limit 1.5; on 48 fresh seeds main gives 1.476 and this branch 1.630; over all 72, 1.497 and 1.550. No loss of bravery; the test and its limit are unchanged.

After the first CI run, 2026-12-27: `src/domains/cooperation` imported three reads from `src/engine`, which the layer contract forbids. The engine now hands them in: `asking_view(state)` builds the small `AskingView` (the state, who can be told, where an objective is) for `CooperationPhase`; behaviour is the same. The live signal golden is recorded again: the one difference is the new always-on step, one more phase run each tick; modes and costs are equal.

Cost, not a limit: with 100 bodies packed within reach of each other `CooperationPhase` takes about 150 ms against 75 ms on main, since every candidate is now checked for perceiving the asker. The perf test only warns, and it warned on main already.

## Test Summary

After the layer repair, 2026-12-27: kernel, engine, architecture, tools and mechanic scenarios 6517 passed, 4 skipped, 5 xfailed; cooperation, social and campaign wiring 685 passed; 17 layer contracts kept.

Final code, 2026-12-27: unit and engine 3182 passed, 3 skipped; mechanic scenarios and domain integration 868 passed, 4 xfailed; architecture and tools 2369 after one repair; mypy and health clean. The scene `test_a_helper_walks_to_the_told_place.py` runs the real kernel for a hero and a wolf, on both routes, with the control that without the need nobody asks. Slow lane: the bravery test is red on its own 24 seeds, see Implementation Notes.

Rest of step 3: the scorer, materialization and objective tests stage a LOAN where a recruitment was only an example, and assert that a recruitment spawns no project. The leadership influence tests are removed, among them `test_a_member_of_a_living_leader_still_takes_the_leaders_objective_in_the_second_choice`.

New: `tests/unit/ai/goals/test_agreed_task_scorer.py`, `tests/unit/strategic/test_agreed_task_walk.py`, additions in `tests/unit/content/test_ask_settings.py`, and the real-kernel scenes `tests/mechanic_scenarios/test_a_helper_walks_to_the_told_place.py` (sequential and worker routes, two kinds). The pin of unbound files moved from 296 to 297.

## Files Changed

`src/ai/goals/agreed_task.py`, `src/ai/goals/__init__.py`, `src/ai/goals/live_record_route.py`, `src/systems/strategic_systems/entity_target_objective.py`, `src/core/strategic.py`, `src/content/{ask_settings,settings_schema,matrix_settings}.py`, `data/content/strategy/{ask_settings,activity_settings}.yaml`, `docs/mechanics/{04_strategic_cognition,07_social_political_dynamics,content_usage_matrix}.md`, the tests above and `tests/unit/tools/test_mechanism_registry_completeness_check.py`. Rest of step 3: `src/ai/goals/social_contract_scorer.py`, `src/systems/social_systems/{contracts,party}.py`, `src/systems/strategic_systems/intelligence.py`, `docs/simulation/social_systems_contract.md`, chapters 04 and 07, `tests/unit/ai/goals/test_social_contract_goal_scorer.py`, `tests/unit/strategic/{test_social_contract_materialization,test_strategic_social_contracts,test_contract_objective}.py`, `tests/unit/social/{test_social_lifecycle,test_party_coordination}.py`.

Also `src/core/{agreed_task,canonical_strata}.py`, `src/engine/{agreed_task_phase,pipeline_phases/contracts}.py`, `src/domains/cooperation/{phase,providers,services,evaluators}.py`, `docs/performance/phase_inventory.{md,json}`.

## Completion Summary
A body that agrees to help now goes to the place it was told, and drops the task when it is over. A pair holds one agreement at a time.
