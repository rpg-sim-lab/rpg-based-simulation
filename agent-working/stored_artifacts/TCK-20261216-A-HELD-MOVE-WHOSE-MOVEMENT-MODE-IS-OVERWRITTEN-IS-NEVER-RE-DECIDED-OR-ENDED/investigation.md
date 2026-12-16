---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED
artifact_type: investigation
tags: [combat]
---

# Investigation

The observed cases are in the ticket (from q68 snapshots). The writer trace is added here.

## Writer trace (code reading at e6e560df8 src, plus q68 snapshots; no new run)

### Why the body is then stuck (inspected)
- `src/engine/candidate_selector.py` `tracked_move_kind` decides "tracking" from `navigation.movement_mode` (PURSUE, INTERCEPT, or a mode plus reason). WANDER and REGROUP with no reason return None.
- So `tracked_move_complete` returns False for a dead target, and `scheduler.py` `_is_pursuit_woken` returns False.
- `src/engine/executor.py` (held-move dispatch, and the same rule in the worker) re-emits `payload["target_position"]` every time the move runs, refreshed from the live target only when tracking. A new walk target written by the brain or by strategy is therefore overwritten by the old pursuit point, and the new decision is lost.

### Writers of movement_mode that leave the task in place (inspected; AST scan of every `movement_mode_set=` under src/, perf excluded)
| Writer | Mode | Runs for a body holding a move? |
|---|---|---|
| `src/engine/tactical_objective.py:53` `_walk_to` (callers 77, 119) | WANDER | yes, on any woken brain run; no check of the held task |
| `src/strategy/destination_suppression.py:171-178` `regroup_to_town_update`, called at `src/systems/strategic_systems/intelligence.py:300` and `:568` | REGROUP | yes, strategic pass, body carries items; no check of the held task |
| `src/systems/strategic_systems/redirection.py:143` | REGROUP | no caller found (inspected) |
| `src/engine/blacksmith.py:251` | WANDER | only when a craft completes |
| `src/engine/pipeline_phases/actions.py:104` | WANDER | only from HOLD |

Other writers either set the task in the same update (the tactical branches, `_flight_update`) or write HOLD or a pinned RETREAT (`tactical.py:555`, `tactical_flight_guard.py:103`). RETREAT with no tracking reason also reads as untracked; not observed here.

### The observed cases
- hero_guild s42 500t head, body 10: mode changes between snapshot t100 and t101. t100 is one of its two cadence wakes (spy.json: t90, t100), so its brain ran. Writer `_walk_to`: **inferred** by elimination (WANDER, task unchanged, not crafting, mode was not HOLD).
- crowded_frontier s456 200t at #1133, body 16: PURSUE to REGROUP between t115 and t116, reason None. Writer `regroup_to_town_update`: **inferred** by elimination (tactical REGROUP sets a task with reason REGROUP). Which of the two call sites: not determined.
- urban_political s456 500t pre-#1133, body 17: not traced individually.
- Why body 10 stays at (33,22) beside the corpse tile (33,21) instead of arriving: not traced.

### Age, corrected
The writers predate #1133 and #1139. But the hero_guild instance is triggered by #1139's own cadence wake: the wake runs the brain, the brain answers with a walk, and the walk removes the tracking that the wake and the completion rule need. So "older than both merges" holds for the mechanism (the crowded and urban cases have no cadence wake), not for that instance.

### Against ubuntu's R3a
No writer is in `legality.py`, `occupancy_snapshot.py` or move-conflict resolution; those only read the mode.


## After the fix (added at close, from runs q71 and q72)
- crowded_frontier s42 body 12 (executed): `SEEK_COVER` created tick 238 (`tactical.py`), threat dies at 300-303, no update sets a mode afterwards, ends at 1148 on the need wake. Present on base. Covered by the target-gone rule.
- Body 19 on 30186b082 (executed): `STALEMATE_BREAK` held 452-1141 on one tile with `holds_move` never called for it, so the town-walk suppression did not cause it. Such a move has no end rule; left open.
