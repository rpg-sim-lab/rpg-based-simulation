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
A walk belongs to its goal and ends with it. A stored walk whose purpose names a project kind the body holds no active or suspended project of is not walked: it is cleared.

## Place
One step of the walk layer, over every body with a walk target, each tick, before position swaps and movement routing (`engine/pipeline.py` ~314). Not inside candidate selection, which skips budget-cut, action-holding and engaged bodies; not in the strategic pass, where an ended project is not urgent and the clear runs on the slow path only, so a stale walk could live about the population in ticks under load.

- Judged: the stored target's purpose against the tick-start state's projects. No kind, goal or species is named.
- Left alone: purpose none or "none" (old saves, walks with no project); mode RETREAT (flight, keep-away, leash return, kiting); a tick whose update stages a new target that is not a re-emit of the stored one.
- The clear is typed, and removes a same-tick re-emit of the stored target (a set would otherwise beat the clear).
- A held move for that walk ends in the same update. Its own end, not the suppression end that clearing alone would produce at the next dispatch (`strategy/destination_suppression.py` 175-176).
- The strategic pass writes an adopted goal's target when the tile OR the purpose differs (today only the tile, `intelligence.py` ~545), so a new goal at the old tile takes the walk over.

## Why not "only the goal's own walk"
The purpose holds a kind and a mode. No mode marks the goal's own walk: adoption keeps the previous mode, and tactical steps carry the current project's kind. A marker would be a new saved field. So a tactical step (regroup, guard, reposition, intercept, pursue, stalemate break) whose project ends mid-step is cleared too; the next tactical turn writes it again. Cost: at most one step.

## Same tick
The new goal and its walk apply together at the end of the tick, so the next tick sees a held kind.

## Behaviour changes
- A meal, rest or other goal that completes on the way stops the walk there. Wanted (planner).
- A body stops walking back to where a finished goal sent it.

## Limits
- By kind: with two projects of one kind (possible for adventure, contract and career records, and for detours) the walk of the ended one is kept while the other lives.
- A walk inherited in RETREAT mode by an adopted goal is not cleared.
- Arrival completion for goals that have none is not added.

## Writers with no purpose or "none"
Only `systems/strategic_systems/redirection.py` (96, 124) writes no purpose, and nothing was found to call it. "none" comes from any writer while there is no current project. An old save loads purpose none; a held move's re-emit of it already ends typed.

## Side readers
Looting or channelling at a stale target (`engine/pipeline_phases/interactions.py`) and a group taking a leader's stale tile (`systems/world_systems/groups.py`) end with the target from the next tick. No change in either.

## Commits
1. The rule and its unit tests.
2. The adoption write on a changed purpose.
3. The scene and the Mechanics Bible line.
