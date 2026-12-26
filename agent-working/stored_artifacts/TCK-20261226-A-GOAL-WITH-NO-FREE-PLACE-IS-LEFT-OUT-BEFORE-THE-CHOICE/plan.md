---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE
tags: []
---

# Plan: a goal with no free place is left out before the choice

Source reading only, on main cfcbfa132. Nothing run.

## What the code does today

- The winner loop takes the first score over the floor (20) with a target. It does not look at capacity.
- The gate comes after the project is built: `not route.existing and not has_project_capacity(...) and not escalated_need_wins(...)`. It returns the boredom change only, so no other goal is tried and the lead cleanup is lost.
- `route.existing` is `same_kind_record(strat.projects, goal kind, current_project_id)`.
- When no goal qualifies, the last returns give the lead cleanup **or** the boredom change, never both.

## Change

1. `src/ai/goals/live_record_route.py`: `needs_a_new_place(entity, score) -> bool` = no live record of the score's kind (`same_kind_record`, the gate's own lookup) and not `escalated_need_wins`.
2. `intelligence.py`: when `has_project_capacity` is false, collect the scores that need a new place. The winner loop skips them. The floor, `evaluate_project_switch` (lock and margin) and the live current score are unchanged; the score list itself is not filtered.
3. Delete the old gate: the loop can no longer hand it a goal that needs a place. One home for the rule.
4. The final returns carry both the lead cleanup and the boredom change.
5. Trace: a new outcome `no_free_place` on each left-out candidate that is over the floor and has a target. `build_record` and `write_competition` take the left-out scores. Schema version stays 1 (no reader in the repo switches on the values); the contract doc gets the value.
6. Docs: divergence entry (next free number), ch04 "Project Capacity Counts Live Projects". Parity ledger at the milestone.

Nothing is evicted, no new field, no new tuning value.

## A limit that stays

Adventure route, social contract and occupation change build a project of another kind class than the goal, so `same_kind_record` finds no record for them. With the places full they are left out, as the gate refuses them today. Changing that is not in this ticket.

## The guild join ticket

`TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN`: its harm (a join wins and the pass is lost) is covered by change 2, and a join with a suspended record is still resumed. Proposal: close it in this PR with a scene row for the join, and drop its count step (the trace now names every left-out goal).

## Scenes (real kernel; main as control: each limit-full row must fail there)

A person and a wolf, `max_active_projects` filled with live records.

1. A stronger goal needs a place, a weaker one fits and beats the current project: the weaker one is taken.
2. The fitting goal is under the margin: the current project stays.
3. An escalated hunger need is let in.
4. An exhausted lead is removed on such a pass.
5. The trace row of the left-out goal reads `no_free_place`.

Which goals a wolf can hold three records of is not yet known; the scene is built first and shown failing on main before any source change.

## Order

The ticket puts this after u24's own-land PR, which also changes `intelligence.py`. It is on main (#1408).

## Revert

Revert the PR. No stored state changes.
