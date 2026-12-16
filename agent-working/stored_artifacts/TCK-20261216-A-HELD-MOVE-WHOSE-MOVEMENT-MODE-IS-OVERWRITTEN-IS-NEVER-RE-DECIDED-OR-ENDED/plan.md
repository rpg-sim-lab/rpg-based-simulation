---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED
artifact_type: plan
tags: [combat]
---

# Plan: a movement-mode overwrite ends the held move

Base: main fdc2e0de3. Follows rpg-planner's ruling of 2026-12-16. No src edit before rpg-planner's OK.

## Rule
In `ApplyPath._apply_entity_update_to_dict` (src/engine/apply.py), before `extract_patches`, the update passes through one pure function,
`MovementCandidateSelector.end_overwritten_move(entity, update) -> EntityUpdate` (src/engine/candidate_selector.py, the owner of the move lifecycle).

It fires when all hold:
- `entity.task.work_kind == "ENTITY_MOVE"`;
- `update.navigation.movement_mode_set` is set and differs from `entity.navigation.movement_mode`;
- the update carries no task decision (`task` is None, or both `work_kind_set` and `payload_set` are None).

It adds `TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={})`, keeping an `approach_set` if one is there. It does not touch navigation,
so the new target and mode stand (unlike `tracked_move_completion_update`, which clears the target). It decides nothing.

Why here: apply sees the tick's merged update, so it covers every writer, including a strategic REGROUP merged over the same tick's executor
re-emission. The same function is the staged view used by the actions and movement phases, so they agree with the applied state.
Alternative not taken: a new refine() phase would put the task end into the update (visible to shapers), at the cost of a new pipeline phase.

## Where the ended move lands
The idle encoding (`ENTITY_ACT`, empty payload), as every other move end. The scheduler reads it as `is_idle_act`, so the brain decides next.
`approach_after` drops an approach memory that no longer applies. No completion or wake path changes.

## Writers of movement_mode_set against the rule (inspected, src/, perf excluded)
| Writer | Over a held move | Why |
|---|---|---|
| tactical_objective `_walk_to` | fires if mode was not WANDER | no task |
| destination_suppression `regroup_to_town_update` (intelligence fast path and bridge) | fires if mode was not REGROUP | no task; see Q1 |
| redirection.py:145 | would fire | no task; no caller found |
| blacksmith.py:251 | fires if mode was not WANDER | no task; clears the target, craft done |
| tactical.py:555 and tactical_flight_guard.py:103 (pin RETREAT on own tile) | fires if mode was not RETREAT | no task; today the held move overrides the pin |
| hold_reset_kwargs writers (mode-less walk over a HOLD) | fires | a new walk was decided |
| actions.py `_hold_ends_with_task` | does not fire | only when the update empties the payload |
| actions.py `_hold_in_place` | fires only if the update has no task end | a HOLD over a held move would otherwise freeze it |
| executor / worker re-emission (`reaffirm_move_update`) | does not fire | sets no mode |
| tactical branches, tactical_hold, tactical_avoid, tactical_approach, sleep_debt `collapse_update` | does not fire | task set in the same update (PURSUE to INTERCEPT included) |
| actor_validity, lodging drops | does not fire | sets mode None |
| movement.py, candidate_selector | n/a | readers only |

## Docs and records (same change)
- docs/engine/kernel.md, Sticky-Task Law: a mode overwrite without a task decision ends a held ENTITY_MOVE.
- docs/parity_ledger/combat_movement.yaml: new entry with test_path.
- docs/guidelines/intentional_divergences.md: next number (2.272 or later), with a limits line citing the ticket.
- Ticket: scope updated to include the fix.

## Open questions for rpg-planner
**Q1. The town fallback would end pursuits repeatedly (inferred from code, not run).** Both `regroup_to_town_update` call sites fire whenever a body
carries any item, has no nav write this tick and no objective point. A tactics-issued pursuit matches that. Today the REGROUP only breaks
tracking and the executor keeps re-emitting the pursuit point. Under the rule the pursuit ends, the brain may pursue again, and the next
pass writes REGROUP again. Options:
- (a) as ruled; the kit counts ends by written mode and repeat ends per body, and you decide from the numbers;
- (b) also: a held ENTITY_MOVE owns the direction, so the two fallbacks stay quiet, as they already do for an entity-typed objective.
I recommend (b): without it loot carriers cannot hold a chase. It is one shared condition, not a per-case rule.

**Q2. Same-mode overwrite is not covered.** A walk or REGROUP written in the mode the body already has (a WANDER walk over STALEMATE_BREAK,
town REGROUP over a cohesion REGROUP) does not fire; the re-emission still overwrites the new target. These moves are untracked by kind and
end on their own arrival rules. Keying on the target instead would fire on pursuit refreshes. Proposed: leave it, state it in the limits line.

**Q3.** The ruling asks for an apply-path architecture test. tests/architecture/** belongs to testing-planner, so I put it in tests/unit/engine.
