---
status: active
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING
phase: open
artifact_type: plan
date: 2026-12-26
tags: [economy]
---

# Plan: a node is gathered by one held work (rpg-planner ruling A, 2026-12-26)

## Scope
Nodes only. Ground items and corpses keep the walk-target path unchanged. No new field: "chosen and held" is the stored task, "started" is `interaction.target_node_id`, which only the act sets. So design-fit is not triggered.

## Changes
1. **One adder.** `InteractionPhase` gets a node-work pass over every body in id order (not the dirty set). A body qualifies when its task after this tick's update is held INTERACT on node N, the work is started (stored target N, or the act staged it this tick), and: it stands within `core.arrival.has_arrived` of N (position after this tick's move), did not move this tick, can take from N (charges, capacity), and its acts are not refused. It gets `progress_delta = 1` (set, never added). `InteractionSystem.enforce` keeps the hit, target-change and completion rules.
2. **Ends.** A body with started node work (`kind` not "work") that does not qualify is reset (progress 0), also with no update of its own: the task changed (attack, flight, any other), out of reach, moved, node empty or gone, acts refused. A hit keeps today's line. The held task itself stays as today; a later act starts again and pays again.
3. **Shared refusal check.** `actor_validity`'s condition (dead, inactive, frozen, stunned, asleep) becomes one function, used by both.
4. **The act** (`execute_interact`): out of reach -> readiness unspent, `failure_reason = OUT_OF_RANGE` (added to `_ENDS_HELD_INTERACT_REASONS`), as a refused act today. Work already started on N -> nothing spent, nothing staged. Otherwise readiness -100 and `InteractionUpdate(target N, progress_delta=0)`.
5. **The other two adders go.** `_reach_location_step` stages only the task; `_harvest_at_node` stages the task and lets the held act start it (one start path).
6. **Walk-target path:** a node is never started or advanced by it. A body holding node work is skipped. Where the first takeable thing on the target tile is a node, nothing is taken (as before, an item or corpse under it waits).

Cost: one pass over all bodies per tick reading task and interaction. The interaction phase's access declaration gets the fields it now reads.

## Docs
Bible 03 section 3: the law; charges are lost per completed harvest (to verify against the resolver while coding); a limits line naming ground and corpse looting and the follow-up. Divergence rows are named in the PR body.

## Follow-up (filed in this PR, todos/, engine, P2)
Nothing chooses to loot a ground item or corpse: it happens only by the walk target, also from a distance. A chooser first, then point 5 of the ruling.

## Watch for
u24: worn-gear act in `core_actions.execute_survival` (no shared lines); "a walk ends with its goal" in the movement phase (the hold reads no walk record).
