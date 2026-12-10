---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES
phase: done
artifact_type: test_plan
tags: []
---

# Test plan (written 2026-12-10 before code; S2b-i)

## New tests
1. F1 static allowlist test (tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py): AST scan of src for the true-map helpers and the state reads, an allowlist `(file, function) -> reason`; red on an unlisted hit, on a stale entry, and it reports the count of `S2B_II` entries (F1). Mutants: a new `nearest_building` call in a scorer (red); a removed allowlist line (red).
2. SEEK_WORK picks a known hiring or shop place over the true centre; with none it follows the owner's fallback (pending); both cases tested.
3. The finders read the sign and never the purse: a spy on `_can_pay_shift` and `plan_sale` shows no call at decision time, and one at the door.
4. Arrival recheck and service at the door: a known place that closed or changed since seen; a refusal remembered with its tick; retried only after `place_recheck_ticks`; boundary ticks (window - 1, window).
5. Canonical dict: a body with no refusal keeps its digest (omitted-when-None) and a body with one shows the field, if `refused_tick` is approved.

## Scan and test agree (added 2026-12-10, rpg-planner's note)
The scan script (s2b_f1_scan_v1.py) and test 1 each implement the same AST rules separately, so they can drift. The first run of test 1 with the scan's keys as ALLOWLIST must show **0 unlisted and 0 stale**; that run is the proof that the two agree, and it is recorded in the Test Summary as such. A nonzero count on that run means the two rules differ, and is fixed in the test or the script before anything else.

## F2 spy (carried by the S2b-i kit; the definition is in plan.md section 7)
Hook: wrap the opening-step builders that return a target place (`_seek_work_step`, `_earn_then_buy_step`, the SEARCH rule-0 target) and `known_place_of`/`known_places_of`. One row per choice: `tick, entity_id, step_kind, target_id, target_class, target_pos, in_known_places (place id present in the subject's known_places at that tick), in_current_perception (place id among `perceive_places(...)` at that tick), told (always false until S3)`. **F2 = the count of rows with in_known_places false AND in_current_perception false AND told false; expected 0.** The summary prints rows, F2, and the first 5 offenders with their step kind. Mutant: a step that returns a place the subject never saw (red).

## Proof plan (each step needs an S9 and a HOST GO)
- Level: unit and structural; gate-world proof digests; the hunger rows.
- Proof kind: contract tests with mutants; base vs head twin on the same seeds; the gate rows; the F2 spy run; the hunger rows (owner 11-19) in full.
- Oracle source: the S2a final head and its recorded digests as base; the writer's known places for F2; the 11-19 hunger-row reader.
- Expected effect: gate proof digests move and are named and explained before the S10; F1 = the S2B_II count (not 0 until S2b-ii closes); F2 = 0; the hunger rows are read and reported even if unchanged.
- Selected commands: the new test file; tests/unit/engine, strategic, ai, mechanic_scenarios, integration/scenarios; every test naming the changed modules; mypy_gate (fresh cache); import contracts; tests/architecture; the value-change trees.
