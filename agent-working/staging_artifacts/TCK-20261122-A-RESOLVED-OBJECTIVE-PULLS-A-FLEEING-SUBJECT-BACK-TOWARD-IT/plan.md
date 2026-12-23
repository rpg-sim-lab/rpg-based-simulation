---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
artifact_type: plan
tags: []
---

# Plan, Step A (DRAFT 4: change 1 in design-fit review; change 2 waits for q314, then rpg-planner; no src change yet)

Code facts below are read, not executed. Reading-only history is in `investigation.md`; cases are in `test_plan.md`.

## Measured so far
Run q277 on the old test expectations: 37 failed, 31 passed. A1 5/6, A2 6/6, A3 1/6, A4 gap 40 0/12, A4 gap 6 1/12, A5 6/6, A6 6/6. A7 is split to `TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE`. A1 and A3 expectations were then changed by rpg-planner's rulings of 2026-12-23; not run since.

## Probe (q305, head f6fe5c8a1, 2026-12-23)

Scenario file: 29 failed, 25 passed: A1 1 (goblin 43), A3 5 (all but goblin 42), A4 23 of 24. A2, A5, A6 pass.

- **A4 writers.** Every held-run step toward the finished target is written by `tactical_objective.pursue_objective` -> `_reach_location_step` -> `_walk_to`. In the carried cases the held run also lacks the twin's REGROUP write (`destination_suppression.regroup_to_town_update`, from the fused strategic pass): the reader that lets an objective own the direction. Both are in the table; the probe names no other writer.
- **A4, one shape the predicate may not fix.** Goblin 42 and 49, gap 6, not carried, tick 23: both runs end a flight leg; the twin's strategic pass writes the next leg in the same tick (`intelligence.py:559`) and the held run does not. By reading, the held body still has `p1` as its current ACTIVE project, so this may be project switching rather than a direction reader. Not proven. Run A4 after change 1; if these stay red, it is a second cause to name before any further edit.
- **A3 gaps.** Each gap starts with a move completion. For most, the gap length equals the ticks to the next tactical decision, which is change 2's cause. Three do not:
  - goblin 43 t38 and goblin 49 t58 (11 ticks, dist 7, predator closing): the brain ran next tick and chose no flight. A wake rule alone leaves these red under the current `_breaks` reading; the q314 check is about this reading.
  - small_plant_eater 45 t42 (19 ticks, next decision after 9).
- **Cornered body.** At (40, 40) a flight leg is written with target equal to position. Under change 2 such a leg completes at once, so the brain would run every tick while the body is cornered. Bounded (one decision per tick per cornered body); decide in review whether a zero-length leg wakes.

## rpg-planner rulings on draft 3 (2026-12-23)

- Two PRs, change 1 (A4) first. Change 2 (A3) is its own PR, reviewed after q314.
- Goblin 42 and 49, gap 6: rerun A4 after change 1. If they stay red, name the second cause before any further edit. The predicate is not widened for them.
- Change 2 is option (i), FLIGHT moves only. LEASH_RETURN is out (a home walk, not a flight). A zero-length leg does not wake the brain: a cornered body keeps its cadence.
- Goblin 43 t38 and 49 t58 may be a wrong scenario reading, not a src gap: q314 decides.
- small_plant_eater 45 t42 (19 ticks, decision due after 9) is not explained by change 2: name its cause in change 2's plan.

## Design-fit review 1 (change 1, 2026-12-23): NOT REVIEWABLE (no seam list), one blocker

Read by the reviewer, nothing run. The amendments below are proposed to rpg-planner and replace the matching text under Change 1.

- **Blocker (checked here by reading).** The predicate "status is ACTIVE" would freeze adventure-route projects: `domains/adventure/mapper.py` writes their objective `UNRESOLVED` inside an ACTIVE project, and today it is walked. Proposed: the predicate is "objective is not finished" (status neither RESOLVED nor FAILED). The slow path keeps its `== ACTIVE` as it is (not changed, so it is dropped from the reader table).
- **Seam list.** One seam called from outside its module: `gives_direction(objective: ObjectiveState) -> bool` in `core/strategic.py`. The re-activation stays private to the lodging module. No new field, record or import exception.
- **Re-activation, conditions.** Read the staged project and current project id, not only `entity.strategic` (a same-tick completion or suspension must not be overwritten). Write only when an exit tile was found. An occupancy refusal of the exit still keeps the body lodged while the write survives; state it in the code's limits and test it.
- **Which projects.** Every non-terminal fatigue project (ACTIVE or SUSPENDED) whose active objective is RESOLVED, not only the current one: a suspended one is later resumed unchanged and would have no walk.
- **Same tick.** The strategic pass on the leave tick still sees RESOLVED. A previously blocked leaver can get a REGROUP target that `drop_lodger_targets` drops and counts as `LODGER_TARGET_DROPPED` (documented as expected zero). To be tested; if it counts, rule on it before merge.
- **`_fatigue_target`** returns `(False, None)` when the predicate is false; `(True, None)` would turn a resolved objective into a REST step.
- **Not changed, named.** The need and hunt predicates in `engine/tactical.py` and `opening_steps.py` still count a resolved objective as current or as the need's way. They write no step toward it.
- **Ticket.** Scope 1(a) and the Durable state section say a resolved objective advances or completes in the same pass; the plan keeps the project ACTIVE while lodged. Needs rpg-planner's ruling or a ticket amendment.
- **Added tests.** An adventure-route project still walks; a lodger that switches project while lodged and later resumes fatigue still has a walk.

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

## Change 2 (A3, own PR): no gap between the end of a flight leg and the next decision

A flight leg ends when the body comes within a tile of its point. It then holds an empty `ENTITY_ACT` and waits for its brain cadence, and on those ticks the town walk may write REGROUP. The probe says how many A3 gaps are this; other causes (a woken need path under LAW P, a WARY pursuer giving KEEP_DISTANCE) are not addressed here until it does.

Mechanism for both options, with no new durable record: the scheduler runs the brain for a held move whose end condition holds (a wake, like the need wake), and the move is ended only if that decision wrote no new task.

Decided: (i), a body whose `FLIGHT_REASONS` leg ends, LEASH_RETURN excluded, zero-length legs excluded. Open for its design review: whether ending the move and deciding can be one update at both dispatchers (`executor.py`, `worker_logic.py`).

## Scope guard
No edit to `tactical_flight_guard.py`, `present_threat_terms`, or the threat term. No kind logic, no new constant. Logic goes in small modules (`intelligence.py` and `tactical.py` are under the code-health ratchet).

## Proof, docs, revert
Behaviour change, so hashes move: A1-A6 scenarios, the lodging tests, the standard behaviour evidence for the risk class rpg-planner names (long-run trial #1093 7952409049 is in force until 2026-12-30). Docs: ch04 section 1 limits sentence, AGENCY-07 evidence line, a Bug Fix divergence, a strategic_cognition parity entry, `kernel.md` Sticky-Task Law for the wake. Revert: the PR; no stored field changes.
Changed existing test expectations are an owner ask. The two changes land as two PRs.

## Design-fit triggers
Change 1 adds a shared predicate; change 2 adds a wake rule. Both go to architecture-reviewer (design-fit) before code.
