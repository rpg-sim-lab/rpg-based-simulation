---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS
phase: done
date: 2026-11-30
tags: [combat]
---

# TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS

## Title
A safety retreat holds its tile or steps between two tiles while it's hit, instead of getting away; the cause is to be reproduced

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30. HARD, to reproduce. Split by the designer (R3, drafts/rpg-designer-newborn-flee-ruling.md 7b668cf8) from TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS finding 2. Queued after that ticket.

Two shapes, from the pre-3b traces (recounted by the designer, executed; not re-run on 3b's code):
- main 39 holds SAFETY_PRESSURE_RETREAT on (41,32) from t132, 1 tile from hostile 33, hp 40 to 8, with no decision change seen.
- calib 39 and 40 step between two tiles with hostiles closing and hitting.

Causes are INFERRED, so the first step is an executed read.

Overlap scan (search_docs and graphify: retreat does not escape, flight with no destination, held flight; todos): TCK-20261019-RETREAT-DESTINATION-NEEDS-A-REGION-WOUNDED-SUBJECTS-IN-UNCLAIMED-SPACE-CANNOT-FLEE (no region), TCK-20261101-A-RETREAT-WALKS-TOWARD-THE-THREAT, TCK-20261021-FLIGHT-OSCILLATION-COUNTS-NO-DECISION-TICKS-AND-A-CORNERED-SUBJECT-HOLDS, TCK-20261021-TWO-SUBJECTS-HOLD-A-MUTUAL-THREATENING-FLEE-STANDOFF and TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN are neighbours. None names this shape. The read must say if one of them is the cause; then this closes into it.

## Scope
1. Executed read on main after 3b, of the two shapes' scenario (host slot; ask rpg-planner). Per tick, for the held retreater: the navigation target; whether the brain ran; what `retreat_destination` returned (each candidate and refusal); what `flight_weighs_free_swing` did; the movement failure reason.
2. The fix, by rules fixed before the read:
   - (a) No destination (own tile held), or a destination equal to its own tile: the ruling already made for panic applies ("a flight with no destination is not flight", tactical.py near line 270, divergence 2.114). The SAFETY_PRESSURE_RETREAT branch doesn't take it, and the tick falls through to the branches below.
   - (b) A destination but no distance made: no law yet. Report, and the designer rules (re-decide a failing flight, or fix the step choice). A wake for a held flight is decision-32 territory: owner-confirm.
   - (c) `flight_weighs_free_swing` refused the step: its own law; a FINDING to the designer, no change.
3. Tests for what the read finds, with a living-body control.

## Out of Scope
- The newborn wake (R2, its own ticket), parents defending young, and predation balance.
- Any wake on a hit (TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET, parked by the owner).

## Acceptance Criteria
- The read names, per shape, which of (a), (b) or (c) it is (executed, output cited), or the shape doesn't reproduce on main after 3b and this closes as NOT REPRODUCING.
- Fixed as ruled, with tests; tests/mechanic_scenarios, the touched domains and the checkpoint/digest tests by name green. Kernel pins: any moved output reported with its cause. A repin is an owner ask.

## Related Tickets
- TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (3b, #1024)
- the neighbours in the overlap scan

## Related Docs
- docs/guidelines/intentional_divergences.md 2.76, 2.114, 2.156, 2.200; docs/engine/contracts/tactical_contract.md section 4; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-newborn-flee-ruling.md (7b668cf8), /mnt/data2/rpg-measure/m1close/newborn_deaths_calibration_diagnosis.md (7522a687)
- agent-working/stored_artifacts/TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS/ (plan, test_plan, investigation)

## Related Code Areas
- src/engine/tactical.py (SAFETY_PRESSURE_RETREAT), src/engine/tactical_destinations.py (retreat_destination), src/engine/tactical_flight_guard.py, src/engine/tactical_avoid.py (_retreat)

## Assumptions / Open Questions
- A hit body standing under a held flight for >= 3 hits in 30 t is the shape the 3b own-job counts as FC-3 (the designer's definition). Its rows are evidence here if they show it.
- Its M1 place is the owner's. The default is after the newborn ticket.

## Durable state, lifecycle and clocks
- No new state expected; to be stated at plan time.

## Implementation Notes
- 2026-11-30, executed read (main 56b538ac6, script 973d46f3, launcher 4e5d009d, S9 #715 7272552120 with amendment 7272554713; out_1, wrapped hash = plain hash ef6b18ec): class (b) for both newborns; rule (a) 0 ticks, rule (c) 0 ticks.
- Cause (designer ruling 9663f631): a missing arrival end, not a failing step. `arrived_in_area` ends KEEP_DISTANCE, FLEE_THREAT, AVOID_HOSTILE and PANIC_RETREAT on arrival (2.113, 2.114) but not SAFETY_PRESSURE_RETREAT, which is in FLIGHT_REASONS; a held move runs no brain.
- Fix: `SAFETY_PRESSURE_RETREAT` joins the within-a-tile group of `arrived_in_area` (src/engine/candidate_selector.py, one line). Bug Fix; divergence 2.254 (provisional) and 2.113 amended. BEHAVIOUR CHANGE: an arrived safety retreat now ends and the body decides again at its cadence (owner decision #715 7272971741). No rule-(a) gameplay change: the ab05828b rule (a) change and its tests are withdrawn.
- PINNED EXPECTATION CHANGED, owner decision #715 7272971741 (ask 95d796dc; designer answer b3297d47): in tests/unit/engine/test_move_completes_on_arriving_in_its_area.py the row `SAFETY_PRESSURE_RETREAT` of `test_a_move_without_an_area_is_not_ended_by_standing_near_its_point` (listed since e5cba62c6, where it took PANIC_RETREAT's place, with no recorded reason) moves to the within-a-tile group. The row change is named in the PR body.

## Test Summary
Result: 1 failed (tests/unit: the known flake `tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process`, TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN; it passes alone, 1 passed in 1.36s), 1 strict xfail added by owner decision (`test_real_campaign_episode_makes_deliberate_attacks`, #715 7277401976, 1 of 3 at seed 42), no xpass; every other chunk green. Executed (rpg-implementer-3, 2026-11-30), gate filter "not slow and not extra_slow", 3G cap, one process, on head 05a8f3a2d (main 6d7b8f93c merged; the later commits are docs only, src, data and tests byte-equal):
- Red first (the branch's test file on main 17b1a2b19 code, scratch copy): 6 failed, 18 passed (the SAFETY_PRESSURE_RETREAT within-a-tile row; fractional point at0, at1, at2; own-tile point ends at once; both dispatchers equal for a safety retreat). On the branch: green.
- Focus set 129 passed (the test file, test_conflict04_movement_layer, test_newborn_first_decision_through_the_kernel, test_born_body_decides_on_its_first_tick, test_engaged_adjacent_hostile_takes_no_stored_step, test_pressure_perception_consumers, test_safety_retreat_needs_present_threat). tests/unit/engine 1702 passed, 3 skipped; unit/tactical 124 passed; unit/movement 150 passed; mechanic_scenarios 149 passed, 2 xfailed.
- tests/unit 1 failed (the flake), 11977 passed, 6 skipped; tests/integration 1148 passed, 6 skipped, 2 xfailed; tests/architecture 262 passed; checkpoint/digest 279 passed; both wiring files with -m "": 13 passed, 1 xfailed; static + mechanism registry completeness + test_generate_registry 261 passed; mypy rc=0; code health OK (3 new, 2 worse, 127 improved, 48 gone, 3366 unchanged, 5 report-only); import contracts 17 kept, 0 broken.
- The deliberate-attacks test (executed): main gives 3 attacks, the fix gives 1 (seed 42, 70 ticks); a mutant of the fix without SAFETY_PRESSURE_RETREAT in `arrived_in_area` equals main (#1035's head) at all 70 state hashes; designer verdict EXPLAINED (385b5a03). The first differing tick is 11: body 19's held safety retreat ended on arrival at tick 10. Body 37's two attacks (ticks 23 and 63 on main) are not traced.
- Own-job read (S9 #715 7278552742; script 973d46f3, launcher 4e5d009d unchanged; fresh archives; wrapped hash = plain hash on both arms; BRANCH e438a459, BASE fad29f9e): per newborn on the fix head, for the first held move: newborn 39 (alive to tick 181), target (40.0, 14.13), within a tile at state 126, (i) no later state of that move PASS, (ii) 3 evaluate calls from that state PASS, (iii) max 1 consecutive state within a tile PASS; newborn 40 (alive to tick 162), target (40.0, 17.50), within a tile at 124, (i) PASS, (ii) 3 calls PASS, (iii) PASS. Later moves, as the script gives them: newborn 39's second move, target (38.24, 10.0), within a tile at 166: (i) PASS, (iii) PASS, (ii) evaluate calls from that state 1 (FAIL if (ii) is counted per move; the designer reads (ii) per newborn, on its first move, PASS, 64a40075); its third move and newborn 40's later moves: (ii) NOT MEASURED (no body alive 11 ticks after), (i) and (iii) PASS. BASE bite control (main 6d7b8f93c): newborn 39 the same move held for 27 later states (i) FAIL, 1 call (ii) FAIL, 5 consecutive (iii) FAIL; newborn 40 23 later states (i) FAIL, 0 calls (ii) FAIL, 12 consecutive (iii) FAIL; both newborns reach a point on both arms. Survival is reported, not a bar (fix 181/162 ticks, main 154/147).
- Three-world kit (af253219, signal not a bar; ARM=fix, BASE_SPY=0, s42, 5000 t): executed; the three final plain hashes are identical to FC-1's own job (crowded 997e27c2, frontier 1e0d2ccd, urban 8db460cf), the reported rows are equal to FC-1's (combat starts, deaths by cause, flee episodes by cause), tree checks before and after EQUAL, every H1 FIX/PN/PX/PH/PI row PASS, FC-1 rows 0. Read by the designer as "not exercised": the change did not alter these worlds' states, so they say nothing about it; SAFETY_PRESSURE_RETREAT arrivals in them were not counted directly.
- Designer read of the own job (64a40075): PASS, enough for the PR. NOT fixed, both under TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET (2.254 Disclosed): idle waits of up to 8 states under hits after an arrival (newborn 39 at 167 to 171 and 174 to 181, newborn 40 at 155 to 160); one held flight still short of its point for 20 states while hit three times (newborn 40, 135 to 154). Found here, filed, not caused by this change: a body at 0 hp stays alive for two states (TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-...).
- Not shown: any effect on fights in real worlds; one seed.

## Files Changed
- src/engine/candidate_selector.py (`arrived_in_area`: SAFETY_PRESSURE_RETREAT joins the within-a-tile group; docstring).
- tests/unit/engine/test_move_completes_on_arriving_in_its_area.py (the pinned row moved out of "move without an area", owner decision #715 7272971741; new tests: within-a-tile row, fractional point, own-tile point, both dispatchers, controls).
- tests/integration/campaigns/test_catalog_entity_spawn_wiring.py (the strict xfail marker alone, owner decision #715 7277401976).
- docs/guidelines/intentional_divergences.md (2.113 item (5); 2.254), docs/parity_ledger/combat_movement.yaml (COMB-345), docs/engine/contracts/tactical_contract.md, docs/engine/known_limitations.md (the deliberate-attack test line reworded; no limit line lost).
- agent-working/tickets/todos/TCK-20261006-CAMPAIGN-EPISODE-COMBAT-TEST-RED-BECAUSE-NO-DELIBERATE-ATTACK-ONLY-OPPORTUNITY-ATTACKS.md (a dated count note, 3 to 1 at seed 42), this ticket, its stored artifacts (plan, test_plan, investigation), docs/REGISTRY.yaml.

## Completion Summary
An arrived held safety retreat now ends within a tile of its point, as the other flights do, so the body decides again instead of standing on its point under hits (divergence 2.254, 2.113 amended, COMB-345). BEHAVIOUR CHANGE: what an arrived safety-retreat body does next changes; the own-job read passes on the fix and fails on main. Known gaps: the deliberate-attacks test is a strict xfail again (1 of 3 at seed 42; a fall from 1 to 0 is not caught while xfailed), body 37's two attacks were not traced, one seed, and no effect on fights in real worlds is shown.
