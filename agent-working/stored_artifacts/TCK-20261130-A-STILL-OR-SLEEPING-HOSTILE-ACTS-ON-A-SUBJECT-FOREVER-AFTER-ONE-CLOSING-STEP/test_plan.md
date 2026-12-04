---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP
artifact_type: test_plan
---

Status at close (2026-11-30): this test plan was written BEFORE the build. Tests 1 to 8 are in tests/unit/engine/test_closing_is_an_act_only_while_recent.py; the (iii) row is in test_appraisal.py; the data-value rows are in test_engagement_hold.py. Test 3 was reworked to a body asleep by task (not lodged). Results are in the ticket's Test Summary.

# Test plan: closing is an act only while recent

Each new test must FAIL on main where it is the changed behaviour, and is written first (red, then green).

New unit tests (a new file tests/unit/engine/test_closing_is_an_act_only_while_recent.py):
1. A hostile that closed and has stood longer than W: `hostile_acts_on`, `need_yields`, `is_engaged`, the TARGETED term and appraisal THREATENING are all False (red on main: all True).
2. Boundary: last move exactly W ticks ago acts; W + 1 does not (red on main for W + 1).
3. Asleep after a close (lodged or collapsed, `last_moved_tick` old): not acting.
4. A live mover closing every step (stamped tick - 1 each tick over several ticks) still acts, engaged, THREATENING, TARGETED (green on main, stays green).
5. A hit within its window still acts after the closing has lapsed (hit window 10, closing stale): `hostile_acts_on` True via `_hit_acts_on`.
6. `last_moved_tick` is None: closing not read (red on main).
7. Decision 32: `unengaged_adjacent_hostile` is True for an adjacent still hostile that closed long ago, so the 2-tick wake returns (red on main: engaged, so no wake).
8. A tickless call (`coming_for(tick=None)`, `is_engaged(tick=None)`) reads no closing (pins the rule for None; red on main).
9. Data: `closing_recent_ticks` below 1 refuses at load, like `engagement_hold_ticks` (the neighbour's load test pattern in test_engagement_hold.py).
10. The kernel scene: a resting hostile 3 tiles away that stepped once, subject starving: the need escalates after W ticks (mechanic_scenario, sibling of test_engaged_subject_does_not_walk_a_stored_target_through_kernel.py).

Existing tests that need a fixture stamp (`last_moved_tick = tick - 1`): the 12 files listed in investigation.md section 2, plus the movement_target and unengaged_adjacent_hostile callers with a default clock. A test whose EXPECTATION flips is a designer question, not an edit.

Regression and gate runs: tests/unit/engine, tests/unit/tactical, tests/unit/ai, tests/unit/strategic, tests/unit/movement, tests/mechanic_scenarios, tests/integration (slow tests named), tests/architecture, mypy, import contracts, code-health gate, the registry check. The catalog-fingerprint tests are listed by name once the data value is added.

Own job: stage 1 plan only, after its S9.
