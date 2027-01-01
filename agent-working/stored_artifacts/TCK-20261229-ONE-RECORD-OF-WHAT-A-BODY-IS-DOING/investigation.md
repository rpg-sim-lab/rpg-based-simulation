---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING
artifact_type: investigation
---

# Investigation: what tells "busy" today (read from the code, nothing run)

## Who reads "busy" from the task
| Place | What it reads |
|---|---|
| `src/engine/scheduler.py` (work selection) | awake rest, `WORK`, `INTERACT` payloads |
| `src/engine/tactical.py` (carry on; follow the leader) | `INTERACT`, `work_shift.shift_held` |
| `src/engine/interruption.py` | sleeper or `WORK` |
| `src/engine/danger_reports.py` (`_RELEASABLE_ACTIONS`) | `WORK`, `INTERACT` |
| `src/ai/goals/live_record_route.py` | `shift_held` |
| `src/engine/pipeline_phases/actions.py` | when a held task ends |
| `src/engine/pipeline_phases/interactions.py` (`held_node_of`) | `INTERACT` and target |

Also: `src/core/hold_mode.action_task_is_live` (any action task), `src/systems/strategic_systems/blocker_lifecycle.py` (last task `INTERACT`).

## Harvest, two places
- Live: `InteractionPhase.advance_held_gathering` gives +1 a tick; `InteractionSystem.enforce` (`src/engine/interaction.py`) stops and ends it. Length `node.required_ticks`, else 10. Stop on a hit above 5 % of max health or of 10 points (`_interrupted`), a move, another target.
- `HarvestSystem.update` (`src/systems/world_systems/harvesting.py`, `harvest_duration`): no caller in `src/`; tests call it. `actions/harvest.py` and `actions/loot.py` start an `InteractionUpdate`.

## Looting from walking onto a thing
`InteractionPhase.route_interaction_intent` -> `_take_update` -> `InteractionSystem.enforce`. **It takes 10 ticks today** (the non-node default), so ground items, corpses and chests do have a number in the code.

## Paid work
`work_shift.py`: the start tick is in the `WORK` task payload (`shift_start`, set by `building_arrival.py`); 200 ticks, 6 coins; the progress is counted on `InteractionComponent` (`kind="work"`).

## Who writes, saves, hashes
Writers: `InteractionPatch` (`patches.py`), `TaskPatch`. Saved: the pickle of `AuthoritativeState` with the field list checked by `checkpoint_schema` and filled by `checkpoint_fields.FIELD_RULES`. Hashed: `EntityState.to_canonical_dict`. A body is hand-copied in `ApplyPath._fast_replace_entity`, `EntityState.to_readonly` and two `archetype_factory` helpers: each must carry a new field.

## For later steps
- `actor_validity` rebuilds the update of a refused actor: a `clear` for a dead or stunned body must survive it (step 2).
- The plan's "today's rule" for a hit is "more than 5 % or 10 and above"; the code is `damage > 5 %` or `damage >= 10`.
- `decision_settings.yaml` has its own `head_start: 15`; the action family's common head start repeats the value.
