---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO
date: 2026-12-26
tags: [cognition]
---

# plan: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO

## Rule
A walk belongs to what chose it. A stored walk whose purpose names a project kind is cleared, and not walked, only when the body holds NEITHER an active or suspended project of that kind NOR a held intent (`task.held_intent`, any action; none is named). When the brain drops the intent, the next tick judges the walk again. No movement mode is read, there is no exemption list and no new field.

## Place
One step of the walk layer, over every body with a walk target, each tick, after action routing and before position swaps and movement routing (`engine/pipeline.py` ~314), so a re-emit staged by the executor or action routing is visible to it and swaps and routing see its clear. Not inside candidate selection, which skips budget-cut, action-holding and engaged bodies; not in the strategic pass, where an ended project is not urgent and the clear runs on the slow path only, so a stale walk could live about the population in ticks under load.

- Judged: the stored target's purpose against the tick-start state's projects, and the held intent with this tick's staged set or clear on it. No kind, goal, species or action is named.
- Left alone: purpose none or "none" (old saves, walks with no project); a tick whose update stages a new target that is not a re-emit of the stored one.
- A flight's reason is the threat, not the project it is filed under. Read, not run: flight and keep-away leave the brain through `_leave` with their action (`engine/tactical.py` 305-311), every way of carrying out a strike, kiting included, through the `strike` partial with STRIKE (375), so they hold an intent. A brain run that chooses nothing clears it (`_leave` 137-144, `decide.with_intent` 176-184). A body in a held flight move runs no brain until the move ends, so its intent and walk stay until then.
- Leash return (241, 323) and the group and contract steps (344-369) hold no intent: they are tactical steps, written again next turn.
- The clear is typed, and removes a same-tick re-emit of the stored target (a set would otherwise beat the clear).
- A held move for that walk ends in the same update. Its own end, not the suppression end that clearing alone would produce at the next dispatch (`strategy/destination_suppression.py` 175-176).
- The strategic pass writes an adopted goal's target when the tile OR the purpose differs (today only the tile, `intelligence.py` ~545), so a new goal at the old tile takes the walk over.

## Seams
New module `src/engine/walk_ownership.py`:
- `clear_orphaned_walks(state: AuthoritativeState, update: StateUpdate) -> StateUpdate`: the pipeline step, called by `AuthoritativeApplyPipeline` through `run_phase("walk_ownership", ...)`. Its one outside caller.
- `WalkEndedWithItsGoal(EntityUpdate)`: the typed end of a held `ENTITY_MOVE` (target cleared, idle `ENTITY_ACT`, empty payload), the shape of `DestinationSuppressedEnd` under its own type, so it is not counted as a suppression.

No signature changes. The adoption write change is inside `intelligence.py`.

## Why not "only the goal's own walk"
The purpose holds a kind and a mode. No mode marks the goal's own walk: adoption keeps the previous mode, and tactical steps carry the current project's kind. A marker would be a new saved field. So a step that holds no intent (leash return, regroup, guard, and any other) whose project ends mid-step is cleared; the next tactical turn writes it again. Cost: no step until the body's next brain turn (up to 9 ticks).

## Same tick
- A new goal of another kind and its walk apply together at the end of the tick, so the next tick sees a held kind; its set beats the clear (`engine/patches.py` ~277).
- A new goal of the SAME kind at the same tile and mode, in the tick the step cleared the old walk: the pass would see an equal target and purpose and write nothing, and the clear would win. So the adoption writes when the tile differs, the purpose differs, OR the stored walk is orphaned (its kind is not held in the tick-start state). Not on any staged clear: lodging, sleep debt and a hold clear on purpose, and a set would beat them. Unit rows: a new kind at the same tile, and the same kind restarted in the clearing tick.

## Behaviour changes
- A meal, rest or other goal that completes on the way stops the walk there. Wanted (planner).
- A body stops walking back to where a finished goal sent it.

## Limits
- Any held intent keeps the walk, also one that did not choose it (an eating body keeps an old walk until the brain drops the intent).
- A group follower's walk to a shared target carries the follower's own project kind, so it ends when that project ends, related to the group or not; a follower with no project has purpose "none", and that walk never ends by this rule.
- A future walk written without a project is not covered.
- A follower with no project walks to the group's target with purpose "none": the group's walk should belong to the group. Open, in the ticket.
- By kind: with two projects of one kind (possible for adventure, contract and career records, and for detours) the walk of the ended one is kept while the other lives.
- Arrival completion for goals that have none is not added.

## Writers with no purpose or "none"
Only `systems/strategic_systems/redirection.py` (96, 124) writes no purpose, and nothing was found to call it. "none" comes from any writer while there is no current project. An old save loads purpose none; a held move's re-emit of it already ends typed.

## Side readers
Looting or channelling at a stale target (`engine/pipeline_phases/interactions.py`) and a group taking a leader's stale tile (`systems/world_systems/groups.py`) end with the target from the next tick. No change in either.

## Cost and events
One more pass per tick over the bodies that hold a walk target only. The clear is typed; it is counted through an existing event record if one fits, and no new event is added.

## Commits
1. The rule and its unit tests.
2. The adoption write on a changed purpose.
3. The scene, the Mechanics Bible line and the pipeline step in `docs/engine/authoritative_pipeline.md`.
