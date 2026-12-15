---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN
phase: open
date: 2026-12-15
tags: [combat, cognition]
artifact_type: plan
---

# Plan (for rpg-planner's ruling before Implement)

## 1. Release (ticket scope 1)
- `scheduler.py`: a holder of an entity-tracking move (`_tracked_move_kind` not None) is woken on `should_run(tick, id, cadence)`. The task is kept, so the brain sees it.
- Cadence 10, in data: `data/content/movement/pursuit_settings.yaml`, a one-record catalog family like `wayround_settings`.
- Proposed ruling: never throttled, like the need wake. A LOD-throttled wake would leave the lock unbounded for far bodies. Cost: at most one brain run per pursuer per 10 ticks.

## 2. What the brain sees: an approach that does not close (general rule)
- Every tracked-move emission records the Manhattan distance to its quarry (`PURSUE`, `INTERCEPT`, `BRACKETING`).
- At a later decision on the same quarry, the approach has "not closed" when the distance now is not below the recorded one.
- Then, if the quarry is itself on an entity-tracking move and outranks the subject (`get_entity_priority`, then id), the subject stands and lets it come: a typed `HOLD` wait, reason `AWAIT_QUARRY`, `target_clear`, movement mode `HOLD` (the shape of `WATCH_HOSTILE`).
- Otherwise it pursues as today. A fleeing quarry is not on a tracking move, so a chase is unchanged.
- The order is total, so in any cycle of pursuers at least one body holds and at least one advances. A stationary body at (1,1) is reached by the other's next step, whichever axis it takes.
- The rule runs before the goal-lock branch, which otherwise absorbs the wake.
- No geometry case: it reads only distance progress, the quarry's task and the existing priority.

## 3. One reach predicate (scope 2)
- `LegalityServiceV2` gets one predicate over distance and effective range (with the weather factor); attack legality, pursuit completion and the wake use it.
- Behaviour change: in bad weather a pursuit no longer completes outside legal range.
- Ranged bodies wake at their own reach. `notice_unengaged_hostile` stays adjacent-only, so at range the woken brain goes on to the fight branch (posture verdicts not applied there).

## 4. Give-up counters (scope 3)
Measure them on the final head. A follow-up ticket if they still cycle without tripping; no change to `wayround_after_event` here.

## Not in this ticket
Step rules; the stationary diagonal streaks (15-30, 17-21), which get a trace follow-up if they persist on the head.

## Open for the planner
1. Is the hold the right different choice, and is reading the quarry's task acceptable as something the subject perceives?
2. Recorded distance in the task payload (beside `stale_ticks`) or a typed field on `TaskComponent`? I propose the typed field: it outlives the tick and drives behaviour.
3. Throttle ruling (section 1).

## Revert
One commit. Files: scheduler, tactical (+ tactical_hold), candidate_selector, legality, state/updates (if typed), settings loader, data file, tests, ch04, ch02, divergences, two parity ledgers. Above the ticket's estimate of 6.

## Rulings and changes (added during Implement, 2026-12-15)
- Tie-break by priority or id: refused. The choice is bravery-weighted with a seeded draw per entity and tick (owner 7651336050).
- Reading the quarry's task: refused (not perception). "In motion" is a perceived recent step or a changed position, judged from where the subject stood at its last decision; its motion carrying it farther off means press on.
- Recorded approach: typed `TaskComponent.approach`. Wake: never throttled, cadence 10 from data.
- Reach predicate takes the weather factor; the melee-in-bad-weather defect it inherits has its own ticket.
- Acceptance bound amended to "within a few cadences, hits > 0" (the choice is stochastic).
