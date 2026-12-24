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

A3 resume check (q314, same head): 5 flights ended beyond THREAT_RANGE and not closing in the A3, A2 and A5 scenes; none resumed within 10 ticks. The per-tick `closed` reading ended no flight too early there.

## rpg-planner rulings on draft 3 (2026-12-23)

- Two PRs, change 1 (A4) first. Change 2 (A3) is its own PR, reviewed after q314.
- Goblin 42 and 49, gap 6: rerun A4 after change 1. If they stay red, name the second cause before any further edit. The predicate is not widened for them.
- Change 2 is option (i), FLIGHT moves only. LEASH_RETURN is out (a home walk, not a flight). A zero-length leg does not wake the brain: a cornered body keeps its cadence.
- Goblin 43 t38 and 49 t58 may be a wrong scenario reading, not a src gap: q314 decides.
- small_plant_eater 45 t42 (19 ticks, decision due after 9) is not explained by change 2: name its cause in change 2's plan.

## Change 1 (A4): a finished objective gives no direction

Design-fit review 1 (2026-12-23): NOT REVIEWABLE (no seam list) and one blocker; its amendments, accepted by rpg-planner, are folded in here.

**Predicate.** "This objective gives direction": status is neither RESOLVED nor FAILED. Not "is ACTIVE": `domains/adventure/mapper.py` writes an adventure-route objective `UNRESOLVED` inside an ACTIVE project and the fast path walks it today.

**Seam list.** One seam called from outside its module: `gives_direction(objective: ObjectiveState) -> bool` in `core/strategic.py`, beside `ObjectiveState`. The re-activation is private to the lodging module. No new field, record or import exception. The predicate reads only the status, so it is coupled to no use case.

| Reader that turns an objective into a step or holds the town walk | Today | Change |
|---|---|---|
| `engine/tactical_objective.py` `pursue_objective` (hostile-free path and pressing-need path) | no status read | no step unless it gives direction |
| `systems/strategic_systems/intelligence.py` fast path, "objective owns the direction" | point or entity target, status not read | reads the predicate |
| `engine/tactical_rest.py` `_fatigue_target` | no status read | returns `(False, None)` when it gives none; `(True, None)` would start a REST where the body stands |

**Limits text.** The slow path keeps `== ACTIVE`, so an UNRESOLVED objective owns the direction in the fast path only. The need and hunt predicates in `engine/tactical.py` and `opening_steps.py` still count a finished objective as current or as the need's way; they write no step toward it. `work_queue` already treats RESOLVED as finished. The probe names no other writer of an A4 step.

**Re-activation (`lodging.place_leavers`).** By reading, the only persisted ACTIVE project with a RESOLVED objective comes from `lodging.resolve_arrival`. A rested body's project is completed; one that leaves unrested keeps it and today gets back to bed only because `pursue_objective` walks the resolved target.

- Which projects: every non-terminal fatigue project (ACTIVE or SUSPENDED) whose active objective is RESOLVED, not only the current one (a suspended one is later resumed unchanged and would have no walk).
- Read the staged project and current project id, so a same-tick completion or suspension is not overwritten.
- Write only when an exit tile was found. An occupancy refusal of the exit keeps the body lodged while the strategic write survives: named in the limits and tested.
- **Ejected, not leaving on its own** (building gone or not functional): no re-activation. Each such project ends `ProjectStatus.ABANDONED`, `ProjectEnd.WAY_CLOSED` through `end_record`. `way_closed_end` covers only the current project, so a SUSPENDED (or other non-current) one gets the same `end_record` from a private helper that leaves the current project and objective ids untouched; the current one also clears them, as `way_closed_end` does.
- Otherwise the objective goes back to ACTIVE, as a `StrategicUpdate` on the leaver's update. The objective stays RESOLVED for as long as the body is lodged (divergence 2.155).
- Order: the strategic pass and the actions phase run before occupancy, so readers see the write from the next tick and the leaver does not move again before then. On the leave tick the strategic pass still sees RESOLVED: a previously blocked leaver can get a REGROUP target that `drop_lodger_targets` drops and counts as `LODGER_TARGET_DROPPED`. Test it; above zero is a case for rpg-planner, the zero is not relaxed.

Alternative not taken: re-activate when the fatigue goal is selected again (`live_record_route`); the body stands for up to a strategic cadence.

**Tests.** A lodger woken unrested steps out with an ACTIVE objective and lodges again when nothing else takes it (fails with the predicate alone). A rested leaver's project is COMPLETED. The lodged state still shows ACTIVE project and RESOLVED objective. An adventure-route project still walks. A lodger that switches project while lodged and later resumes fatigue still has a walk. A lodger ejected from a gone building ends WAY_CLOSED, current and suspended. Exit blocked. `LODGER_TARGET_DROPPED` stays zero.

**Design-fit review 2 (2026-12-23): FIT** (coupling none; read, nothing run). No other project kind was found ACTIVE on a finished objective. Its conditions for the re-activation:

1. The effective project is the last staged entry for that id, else the state record.
2. The effective current id is the staged one if it is not None, else state's (`""` means cleared: never `or`).
3. Do not call `way_closed_end(entity, upd, tick)` for the ejected current project: it reads state's current id and record, and would overwrite a same-tick suspension or blank a newly switched current project. The private helper covers it from the staged values.
4. Filter on the staged status (ACTIVE or SUSPENDED) before `end_record`, which raises on an ended record.

**Grouped lodger (rpg-planner ruling 2026-12-23): fixed, not only limited.** An unrested lodged body keeps its REST until something that outranks sleep takes it (hunger, a threat, a project switch); a group anchor alone does not. `pursue_objective` keeps today's REST re-issue for a body lodged for that fatigue project; `gives_direction` still reads only the status.

**Woken lodger.** The predicate also removes a woken lodger's REST re-issue (`pursue_objective` -> `building_arrival_update`). By reading, with no group the held REST continues and the body stays in; a grouped body far from its anchor gets a REGROUP move and leaves. So the "woken unrested steps out" test must give the body a reason to leave, and the grouped case gets its own test.

## Change 2 (A3, own PR): no gap between the end of a flight leg and the next decision

A flight leg ends when the body comes within a tile of its point. It then holds an empty `ENTITY_ACT` and waits for its brain cadence, and on those ticks the town walk may write REGROUP. The probe says how many A3 gaps are this; other causes (a woken need path under LAW P, a WARY pursuer giving KEEP_DISTANCE) are not addressed here until it does.

Mechanism for both options, with no new durable record: the scheduler runs the brain for a held move whose end condition holds (a wake, like the need wake), and the move is ended only if that decision wrote no new task.

Decided: (i), a body whose `FLIGHT_REASONS` leg ends, LEASH_RETURN excluded, zero-length legs excluded. Open for its design review: whether ending the move and deciding can be one update at both dispatchers (`executor.py`, `worker_logic.py`).

## Change 2, second mechanism: flight hysteresis (rpg-planner ruling 2026-12-23, after q314)

- Goblin 43 t38 and 49 t58 are a real A3 cause. By reading: CLOSING and TARGETED are bounded by THREAT_RANGE (4), so at distance 7 an unwounded, unhit prey has no threat term and drops the flight, then restarts it when the predator comes inside 4. **To confirm from rows:** no other term held at those two ticks. "or the predator closes" stays in `_breaks`.
- Rule (Scope 2 allows hysteresis): a body already in a started flight keeps fleeing while the SAME predator is perceived and its last step closed the distance, also beyond THREAT_RANGE. It ends when that predator stops closing with no term holding, or is no longer perceived.
- Limits: starting a flight is unchanged; no edit to `present_threat_terms`, THREAT_RANGE or the need rules (A5, `need_yields`); no new constant if the existing closing window serves; no new durable field. If "started flight from this predator" cannot be read from the task the body already holds, stop and bring rpg-planner the options.
- Control: with the hold removed, goblin 43 and 49 are red.
- Change 2's design-fit review covers both the wake and the hold.

## Scope guard
No edit to `present_threat_terms` or THREAT_RANGE in either change. `tactical_flight_guard.py`: allowed for change 2 only, and only for the hold; change 1 does not touch it (if the hold fits better outside the guard, change 2's design-fit review decides). No kind logic, no new constant. Logic goes in small modules (`intelligence.py` and `tactical.py` are under the code-health ratchet).

## Proof, docs, revert
Behaviour change, so hashes move: A1-A6 scenarios, the lodging tests, the standard behaviour evidence for the risk class rpg-planner names (long-run trial #1093 7952409049 is in force until 2026-12-30). Docs: ch04 section 1 limits sentence, AGENCY-07 evidence line, a Bug Fix divergence, a strategic_cognition parity entry, `kernel.md` Sticky-Task Law for the wake. Revert: the PR; no stored field changes.
Changed existing test expectations are an owner ask. The two changes land as two PRs.

## Design-fit triggers
Change 1 adds a shared predicate; change 2 adds a wake rule. Both go to architecture-reviewer (design-fit) before code.
