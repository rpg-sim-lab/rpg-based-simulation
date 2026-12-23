---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
artifact_type: plan
tags: []
---

# Plan, Step A (DRAFT 2: awaits the probe, then design-fit review, then rpg-planner; no src change yet)

Code facts below are read, not executed. Reading-only history is in `investigation.md`; cases are in `test_plan.md`.

## Measured so far
Run q277 on the old test expectations: 37 failed, 31 passed. A1 5/6, A2 6/6, A3 1/6, A4 gap 40 0/12, A4 gap 6 1/12, A5 6/6, A6 6/6. A7 is split to `TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE`. A1 and A3 expectations were then changed by rpg-planner's rulings of 2026-12-23; not run since.

## Change 1 (A4): a resolved objective gives no direction

One predicate, "this objective gives direction" (objective status ACTIVE), beside `ObjectiveState`. No new field.

| Reader that turns an objective into a step or holds the town walk | Today | Change |
|---|---|---|
| `engine/tactical_objective.py` `pursue_objective` (hostile-free path and pressing-need path) | no status read | no step unless ACTIVE |
| `systems/strategic_systems/intelligence.py` fast path, "objective owns the direction" | point or entity target, status not read | reads the predicate |
| same file, slow path | already `status == ACTIVE` | reads the predicate |
| `engine/tactical_rest.py`, the fatigue walk position | no status read | reads the predicate |

Not in the list, and why: `engine/tactical.py` need-way helpers read only `target_entity_id` to decide hunt or not; `work_queue.py` already treats RESOLVED as finished. The probe names which of these readers actually wrote the step in each A4 red; a writer missing from the table is added before review.

### Who re-activates the fatigue objective of a lodger that leaves unrested
By reading: nobody. The only persisted ACTIVE project with a RESOLVED objective comes from `lodging.resolve_arrival`. A rested body's project is completed (`pipeline_phases/actions.py`, and the strategic pass). A body that leaves unrested keeps it, and today gets back to bed only because `pursue_objective` walks to the resolved target, where `building_arrival_update` issues REST again. With the predicate alone, that body would stand outside with a current project that gives no step.

So the same change re-activates it: where `lodging.place_leavers` steps a leaver out, a current ACTIVE fatigue project whose active objective is RESOLVED gets that objective back to ACTIVE, as a `StrategicUpdate` on the leaver's update. This keeps today's walk back to bed and the pinned lodged state (#823, divergence 2.155): the objective stays RESOLVED for as long as the body is lodged. A leaver woken by hunger or a threat still switches project through the normal decision.

Order against the readers: the leave step writes in the occupancy phase, so every reader sees ACTIVE from the next tick, and the leaver does not move again before then (2.155).

Alternative not taken: re-activate when the fatigue goal is selected again (`live_record_route`). It waits for a goal pass, so the body stands for up to a strategic cadence.

Tests: a lodger woken unrested steps out with an ACTIVE objective and lodges again when nothing else takes it (fails if only the predicate is added); a rested leaver's project is COMPLETED; the lodged state still shows ACTIVE project and RESOLVED objective.

## Change 2 (A3): no gap between the end of a flight leg and the next decision

A flight leg ends when the body comes within a tile of its point. It then holds an empty `ENTITY_ACT` and waits for its brain cadence, and on those ticks the town walk may write REGROUP. The probe says how many A3 gaps are this; other causes (a woken need path under LAW P, a WARY pursuer giving KEEP_DISTANCE) are not addressed here until it does.

Mechanism for both options, with no new durable record: the scheduler runs the brain for a held move whose end condition holds (a wake, like the need wake), and the move is ended only if that decision wrote no new task.

| | (i) FLIGHT moves only | (ii) any held move |
|---|---|---|
| Who changes | a body whose `FLIGHT_REASONS` leg ends (flee, avoid, panic, safety pressure, leash return) | every body on arriving anywhere: walks, wander, regroup, pursuit |
| Effect | the next leg is chosen the same tick; faction-hostile flights change too | decision rate up for all moving bodies; idle gaps disappear world-wide; far larger hash and balance shift; more tactical passes per tick |
| Cost | small | not measured, expected large |

Recommendation: (i). Open for review: whether LEASH_RETURN belongs (a home walk, not a flight from anything), and whether ending the move and deciding can be one update at both dispatchers (`executor.py`, `worker_logic.py`).

## Scope guard
No edit to `tactical_flight_guard.py`, `present_threat_terms`, or the threat term. No kind logic, no new constant. Logic goes in small modules (`intelligence.py` and `tactical.py` are under the code-health ratchet).

## Proof, docs, revert
Behaviour change, so hashes move: A1-A6 scenarios, the lodging tests, the standard behaviour evidence for the risk class rpg-planner names (long-run trial #1093 7952409049 is in force until 2026-12-30). Docs: ch04 section 1 limits sentence, AGENCY-07 evidence line, a Bug Fix divergence, a strategic_cognition parity entry, `kernel.md` Sticky-Task Law for the wake. Revert: the PR; no stored field changes.
Changed existing test expectations are an owner ask. The two changes may land as two PRs.

## Design-fit triggers
Change 1 adds a shared predicate; change 2 adds a wake rule. Both go to architecture-reviewer (design-fit) before code.
