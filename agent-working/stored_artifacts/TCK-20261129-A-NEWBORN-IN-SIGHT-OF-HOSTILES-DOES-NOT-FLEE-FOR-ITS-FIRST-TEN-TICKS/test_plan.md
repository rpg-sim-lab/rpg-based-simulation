---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
artifact_type: test_plan
tags: []
---

# Test plan

Written before the first run (2026-11-30). Per-test expectations, in tests/unit/engine/test_born_body_decides_on_its_first_tick.py (NOT RUN):

| test | expectation |
|---|---|
| a_born_body_is_scheduled_for_its_brain_on_the_tick_after_its_birth_for_every_id_residue (ids 1-10) | scheduled for ENTITY_BRAIN at BIRTH + 1 (121) for every residue |
| ..._on_the_tick_after_that_only_on_its_own_residue | at BIRTH + 2 scheduled iff (tick + id) % 10 == 0 |
| readiness_zero_does_not_block_the_first_decision | scheduled at 121 with readiness 0 |
| a_world_generated_body_is_not_woken_at_tick_one (birth_tick 0, no parent) | scheduled at tick 1 iff its own residue says so |
| a_body_with_birth_tick_zero_and_a_parent_is_woken_at_tick_one | scheduled at tick 1 for every residue: the rule keys on birth_tick + 1 and the parent field, so such a fixture or carried body is woken once at tick 1 |
| a_born_body_holding_an_action_is_not_interrupted | not scheduled for the brain at 121 (action payload) |
| a_born_body_is_not_woken_on_other_ticks_beyond_its_cadence | id 1: brain at 121, 129, 139 only (range 121-140) |
| a_newborn_with_a_present_threat_holds_a_flight_at_its_first_decision (id 9 on cadence, id 1 nine off) | first decision at 121 is SAFETY_PRESSURE_RETREAT (struck by the hostile, hostile at Manhattan 8) |
| mutant_without_the_rule... | with the check patched to False: id 1 not scheduled at 121 (None); id 9 still flees |
| agency_07_a_newborn_with_no_present_threat_does_not_flee | no hit, hostile at 8, unhurt: reason is not SAFETY_PRESSURE_RETREAT, for both ids |

Not unit tests: test 5 is the read of newborn 40's first decision tick in the controlled-natural-path scenario (read_first_state.py), with no change to test_controlled_natural_path_newborn_in_a_group. Expected red: pinned kernel hashes of worlds with births (repin = owner ask after a per-world reason); a moved hash in a world with no births is a STOP.
Gates at S10: tests/unit, tests/integration, tests/architecture, tests/mechanic_scenarios (S10 filter), tests/unit/engine checkpoint and digest by name, mypy, code health, import contracts.
Kernel tests (tests/mechanic_scenarios/test_newborn_first_decision_through_the_kernel.py, NOT RUN): struck newborn ids 29 (on cadence) and 21 (off) both hold SAFETY_PRESSURE_RETREAT after the first tick_once at state tick 121; unstruck, neither flees; mutant: dropping the rule makes id 21 not flee.
Before the close: STRAT-361 status must go from missing to verified (test_path set) once the tests are green; do not leave it. Divergence 2.251 and STRAT-361 are renumbered after the slot's main merge.
Written before the first run; moved to stored_artifacts at close (2026-11-30). Results are in the ticket's Test Summary.
