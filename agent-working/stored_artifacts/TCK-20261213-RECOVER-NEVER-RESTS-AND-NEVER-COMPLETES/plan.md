---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
date: 2026-12-25
tags: []
---

# Plan: recover rests and ends (shape agreed by rpg-planner-ubuntu)

Ruling: the ticket's Implementation Notes. Order: after PR 1394, the partner PR, and the injured-state PR that adds `data/content/combat/body_states.yaml`.

## The act
1. New held task action `REST_AWAKE` (named for the act; the end lines belong to the recover policy, not the action). Not a sleep action: `is_asleep`, sleep debt and sleep measures are untouched. No new stored field.
2. It uses a bed through the existing `REST` service (same price, admission, claim): paid once, 5 HP once. A refused or lost bed ends the project as way closed, as fatigue does.
3. Emitted at the inn on arrival, and on the body's own tile when no present threat is there. A body already holding it keeps its task: no second claim or charge. A walking step ends it.
4. While held: natural healing at the resting rate and stamina at the resting rate. Sleepers' rates are unchanged.

## Waking and ending
5. The scheduler wakes a holder when a need is pressing (need cadence, staggered by id) or a threat is engaged or closing. A landed blow wakes it on the next tick by the existing `hit_wakes`. The rest then ends only if the ordinary goal comparison picks something else.
6. Lines: start below the injured row's `enter` (0.70) or the lower stamina line; end at or above the injured row's `leave` (0.80) and the upper stamina line. Stamina lines proposed 0.50 and 0.90 (rpg-designer).
7. Winner floor: while recover is chosen (current recover project) and the end lines are not reached, the bid is max(deficit bid, the winner floor 20). Without this the bid is 24 at 70% health and 19.2 at 76%, under the floor. A body that starts at 65% ends at 80%, not 75%. Sleep gets the same effect only partly (it proposes itself while chosen), so this is stated for recover, not copied from sleep.
8. The project completes on the tick the end lines are reached, in the action phase as a rested sleep completes fatigue, and the held act ends with it. The strategic pass completes it too.

## Why not HOLD
A successful HOLD ends its task the same tick, the lodger stay rule would put the body out of bed, and HOLD mode (a guard, an ambusher, a collapse) changes how others pass it. "I rest to heal" would have no typed home. REST with an awake flag would be read as sleep by every REST reader.

## Seam list (added or changed, called from outside its module)
- `core/lodging_rules.py`: `REST_AWAKE: str`, `BED_ACTIONS = frozenset({"REST", REST_AWAKE})`, `def is_resting_awake(task: Any) -> bool`. `keeps_lodging` includes `REST_AWAKE`; `SLEEP_ACTIONS` unchanged.
- `engine/recovery.py` (new): `def recovery_starts(entity: EntityState) -> bool`, `def is_recovered(entity: EntityState) -> bool`, `def recovered_rest_ends(update: EntityUpdate, entity: EntityState, action: str, tick: int) -> EntityUpdate`.
- `content/body_states.py` (from the injured-state PR): `def recovered_health_share() -> float`, reading `injured.leave`, beside `wounded_health_share()`.
- `content/recover_settings.py` (new) with its data file: `def recover_settings() -> RecoverSettings` (`stamina_start: float`, `stamina_end: float`).
- No signature changes to `with_service`, `building_arrival_update` or the scorer protocol.

## Readers that must learn the action (checked at e5c4f534a)
`pipeline_phases/actions.py` (ends-on-success, the survival bypass list, NO_BED_FREE ending), `domain/action_router.py`, `domain/core_actions.py`, `building_services.py` (bed lookup, refusal, the once-only guard), `building_arrival.py` (recover branch and its held guard), `tactical_objective.py` (a step ends it), `apply.py` (both rates), `scheduler.py` (wake). Before code: one search for every other comparison with "REST" or "SLEEP".

## Old saves
A running recover project ends by the new lines. No migration.

## PR body
- Today a body recovers up to 90%; after this it stops at 80% and natural healing does the rest (the ruling).
- Watch: wrong if bodies stand at an inn without healing, or hurt bodies starve while they rest.
- The adventure route gets the destination rule only (the goal's rule: an inn within bed reach and payable, else its own tile, none beside a present threat). Its resting is a follow-up ticket filed in the same PR.

## Files (about 16)
scorers, adventure_scorer, building_arrival, building_services, tactical_objective, tactical, scheduler, pipeline_phases/actions, domain/action_router, domain/core_actions, apply, core/lodging_rules, lodging, strategic intelligence, engine/recovery, content/body_states, content/recover_settings and its data file.

## Conditions from the design-fit reply (FIT)
- `recovered_rest_ends` acts only when the current project is recover.
- The winner floor is read from `TIER5_WINNER_UTILITY_FLOOR`, not copied.
