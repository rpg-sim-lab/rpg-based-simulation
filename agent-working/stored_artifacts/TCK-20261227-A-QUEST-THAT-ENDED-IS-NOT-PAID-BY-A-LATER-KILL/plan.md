---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261227-A-QUEST-THAT-ENDED-IS-NOT-PAID-BY-A-LATER-KILL
date: 2026-12-27
tags: [bug]
---

# Plan: a quest that ended is not paid by a later kill

Written by rpg-planner on 2026-12-27, from reading main 1e02979e1. Nothing was run.
Design-fit: not triggered, because the kill rule takes the live-record condition the explore rule already has; no new record, field or shared mechanism.

## Steps
2. Fix: in `QuestResolutionSystem.evaluate_combat_victory` (src/engine/quests.py) skip a record for which `is_live_project` (src/core/strategic.py) is false. Nothing else in src changes. A SUSPENDED quest is live and still advances.
3. Unit test: new file tests/unit/quest/test_an_ended_quest_is_not_advanced.py. Rows: ABANDONED, COMPLETED project status -> no update; ACTIVE and SUSPENDED -> one update. See tests/unit/quest/test_quest_rewards.py for the shape.
4. Scene: new file tests/mechanic_scenarios/test_a_hunt_that_ended_is_not_paid.py on run_scenario / run_with_control (never its own Kernel), default flags, two kinds of body. Copy the shape of tests/mechanic_scenarios/test_a_guild_quest_is_paid_by_the_town.py. The body holds a one-kill hunt whose record ended (ABANDONED with an end and a tick) and kills the quarry: coin, town treasury and quest_status stay as they were. Control: the same hunt live; it is paid. Assert in both that the quarry died, so that the test cannot pass on a missed fight. Compare coin, not total experience, because the kill itself gives experience.
5. The quest law's sentence in docs/mechanics/04_strategic_cognition.md (or where quests are described): one clause, "a quest that ended is not advanced or paid by a later kill". Divergence 2.318 in docs/guidelines/intentional_divergences.md, class Bug Fix, with the unit test as Verification. File names, no line numbers, in docs.
6. No change to baselines, pins or allowlists. If a check asks for one, stop and report.
7. Checks before the commit: ruff on the touched files. No local pytest: I ask for the tests from the host queue. Commit once with the ticket id. Do not close the ticket; fill Implementation Notes, Files Changed and Test Summary (unrun).
8. Report in at most 12 lines: what changed, what you could not check.

## Files
src/engine/quests.py; tests/unit/quest/test_an_ended_quest_is_not_advanced.py; tests/mechanic_scenarios/test_a_hunt_that_ended_is_not_paid.py; docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md
