---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS
artifact_type: plan
tags: []
---

# Plan: a decided flight holds while the threat holds (A3, flight Step A change 2)

Head read: `rpg-flight-step-a` 7037cd997 (change 1 included). Code facts are read, not run. Gap rows are from q305 (`out_probe1/probe.out`, head f6fe5c8a1, before change 1). rpg-planner ruled on Q1 and Q2 (2026-12-23, below). No `src/` edit until rpg-planner passes on the lead's answer to the design-fit `OWNER_DECISION`.

## What the rows say

| Gap shape | Cases | Cause | Closed by |
|---|---|---|---|
| Leg ends, next decision 1 to 9 ticks later | all five red cases | nothing decides between leg end and cadence | wake |
| goblin 43 t38, goblin 49 t58 (11 ticks, dist 7, closing) | 2 | CLOSING, TARGETED and THREATENING stop at range 4 | hold |
| `KEEP_DISTANCE` leg ends mid-flight (small 43 t30, 44 t54, 45 t29; dist 4 to 5, closing) | 3 | the flight turned into KEEP_DISTANCE, whose leg is not woken | hold (it emits `FLEE_THREAT` instead) |
| Zero-length leg at (40, 40) (small 43 t52, 45 t32 and t42) | 2 | cornered: the leg ends on issue, the task is emptied, the reason is gone until cadence | Q2 |
| small_plant_eater 45 t42 (19 ticks, dist 1, not closing) | 1 | **named cause, by reading:** cornered; at the next decision the still predator is not THREATENING (no close, no hit in the window), so it reads WARY, and `retreat_destination` has no tile, so no flight is emitted | hold (ADJACENT term) plus Q2 |

## Mechanism 1: wake at the end of a flight leg

- `flight_leg_over(entity)`: held `ENTITY_MOVE`, reason in `FLIGHT_REASONS` minus `LEASH_RETURN`, not zero-length, `arrived_in_area`.
- `scheduler._critical_item`: when `flight_leg_over` and `readiness >= 100` (the tick the move dispatcher would end it today), the item is a woken `ENTITY_BRAIN`. No tick is added or removed; the decision replaces the empty end.
- `CognitionDomain.execute_brain` (the one brain entry of both dispatchers): when the subject's leg is over and the decision wrote no task, merge `tracked_move_completion_update` (keeping a `target_set` the decision wrote). This answers the open question: ending and deciding are one update, at one place, for both dispatchers.
- The brain therefore decides while the task still carries the flight's reason, which the hold reads.

## Mechanism 2: the hold

- New module `src/engine/flight_hold.py`, pure and kind-neutral. `held_threats(state, entity, neighbors) -> list[EntityState]`: each perceived neighbour whose id is in the held task's `fled_from` and whose last step closed the distance recently (no range bound) or for which `present_threat_terms(entity, [it], state)` is non-empty. It asks nothing about diet or faction: **the caller decides whom it flees**.
- `tactical_avoid.avoid_what_can_eat_me` (first and only caller now) flees `hood.threatening` plus those of `held_threats` that can eat the subject. `hood.hostiles` still returns first. The emission stays `FLEE_THREAT` through `FlightSite.FLEE_THREAT`, so the free-swing weighing applies as today and `tactical_flight_guard.py` is **not edited**.
- `observed_acts.closed_recently(other, subject, tick) -> bool`: the recency and direction half of `closed_the_distance`, which then calls it after its range test. Same `closing_recent_ticks`; no new constant.
- Starting a flight is unchanged. `present_threat_terms`, `THREAT_RANGE`, appraisal and the need rules are unchanged.
- Faction-hostile flights (`PANIC_RETREAT`, `SAFETY_PRESSURE_RETREAT`, `AVOID_HOSTILE`) get the wake only. This is a split, not a new rule: the owner's rule is kind-neutral and covers every flight. The hostile hold is `TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS`; every red gap here is a `FLEE_THREAT` flight.
- `present_threat_terms` includes WOUNDED, which needs no predator property: a wounded body keeps fleeing its tracked predator until it no longer perceives it. Accepted by rpg-planner; disclosed in the divergence.

## Q1: which predator (ruled: A, rpg-planner 2026-12-23)

The held payload was `{target_position, reason}`. The flight now also writes `fled_from`, the sorted ids fled from. It is written with the flight task, kept on re-emission and in cornered holds, and gone with the task, so it meets the ticket's "no new durable field". Say this in the divergence too. It is not `target_id`, which movement code reads as a tracked target. Rejected: no id (loses "same predator"); inferring from `target_position` (does not identify).

## Q2: a cornered body (ruled: A, rpg-planner 2026-12-23)

A fleeing subject does not go back to an ordinary goal while the same threat holds, so a cornered body still says it is fleeing. A zero-length leg with a flight reason (`target_gated` False and target equals position; `LEASH_RETURN` out) is not ended by arrival. The scheduler treats the body as idle, so the brain runs on the **ordinary cadence**, not every tick, and `execute_brain` ends the leg when the decision writes no task. `is_cornered_flight` must require a flight reason: the free-swing hold writes the same own-tile shape with no task. This changes `arrived_in_area`'s documented "ends at once" for this one case.

## Design-fit review (2026-12-23): OWNER_DECISION

Q1-A and Q2-A agreed. `fled_from` must survive re-emission and cornered holds; `is_cornered_flight` must require a flight reason. Suggested name: `held_threats`. Coupling: the wake is flight-only, the hold predator-only; only one consumer found for each. Reason for the verdict: "flight holds once decided" does not settle leaving faction-hostile flights (`PANIC_RETREAT`, `SAFETY_PRESSURE_RETREAT`, `AVOID_HOSTILE`) without the hold.

## Key, lifecycle, seams (design-fit input)

- Durable change: one payload key `fled_from` (tuple of entity ids) on the held `ENTITY_MOVE` task. Written by the `FLEE_THREAT` emission (its first writer), read only by `held_threats`, gone when the task is replaced or ended. No schema, migration or clock.
- Seams called from outside their module:
  - `MovementCandidateSelector.flight_leg_over(entity: EntityState) -> bool` (scheduler, cognition)
  - `MovementCandidateSelector.is_cornered_flight(entity: EntityState) -> bool` (scheduler, `arrived_in_area`, Q2-A)
  - `flight_hold.held_threats(state: JudgementContext, entity: EntityState, neighbors: Sequence[EntityState]) -> list[EntityState]` (tactical_avoid)
  - `observed_acts.closed_recently(other: EntityState, subject: EntityState, tick: int | None) -> bool` (flight_hold, `closed_the_distance`)
- Mechanism: a new wake rule, beside need, adjacency, pursuit and first-decision wakes.
- Consumers: the wake serves every decided flight of every kind; the hold seam is kind-neutral and serves the predator flight now, hostile flights under their own ticket. Flight Step B (weighing in `flight_weighs_free_swing`) reads the same emission and is not edited. No kind logic.
- Domain: all files route to rpg.

## Files

`src/engine/flight_hold.py` (new), `candidate_selector.py`, `scheduler.py`, `domain/cognition.py`, `tactical_avoid.py`, `observed_acts.py`. Under 150 src lines. `tactical.py` and `intelligence.py` are not edited.

## Tests and controls

- Unit: `flight_leg_over` (each flight reason, `LEASH_RETURN` no, cornered no); scheduler wake at readiness 100 and not below; `execute_brain` ends a finished leg when nothing is decided; `held_threats` (closing at range 7 yes; stale close and no term no; unperceived no; id not in `fled_from` no; no `fled_from` none); the caller drops a held threat that cannot eat the subject.
- Scenarios: the A3 file, 6 cases; remove the change 2 strict xfails that turn green.
- Controls: hold removed, goblin 43 and 49 red; wake removed, A3 red; Q2 change removed, small_plant_eater cornered case red.
- Existing tests naming `move_ends_here`, `arrived_in_area`, `FLEE_THREAT`, closing: run all of them; any changed expectation goes to rpg-planner.
- Two tests answer by running, not reading: a cornered flight keeps `target_gated` False and no other flight leg is read as cornered; a woken flight decision moves the body the same step, on the same tick, as today's next step.
- Re-trace R7 and R6 on the motive kit under its own S9. Hashes move; this change is on the risk list (rpg-planner), so it keeps its own long run.

## Docs

ch04 section 1 limits sentence; AGENCY-07 evidence line; Bug Fix divergence; `strategic_cognition.yaml` entry; `kernel.md` Sticky-Task Law (the flight-leg wake).

## Revert

Revert the PR. An old state simply lacks `fled_from`; a state saved with it is read as an ordinary move.

## Not verified

That both mechanisms turn all 6 A3 cases green (rows predate change 1). The `target_gated` and movement-step points are unverified until the two tests above run.
