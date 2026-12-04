---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP
artifact_type: test_plan
tags: [combat, lifecycle]
---

# Test plan

Written before code (rpg-implementer, 2026-11-30). Tests 1 to 11 of plan.md section 3, each red first on a scratch copy of main (the fix hidden), then green; mutants: defender=None (tests 1, 2), frozen dead_this_tick (E4 only). Files:
- tests/unit/movement/test_opportunity_hit_resolves_on_the_sliding_hp.py (tests 1, 2, 3, 5, 8-11, plus a pipeline class)
- tests/unit/combat or the same file: test 4 (A2 unchanged, #1027 file stays green)
- tests/unit/observability/test_hard_law_monitor_zero_hp_alive.py (test 6)
- AOE row 7: not added (does not reproduce)
- optional kernel scenario tests/mechanic_scenarios/test_zero_hp_alive_through_the_kernel.py
Scoped runs: tests/unit/movement, tests/unit/combat, tests/unit/observability, tests/architecture, mechanic_scenarios, plus code-health/mypy/import-contracts gates; heavy and host runs wait for rpg-planner's slot.

## Proof Plan
- level: unit plus pipeline-level (AuthoritativeApplyPipeline.refine then ApplyPath.apply_generation), then the own job (Z1 to Z3) as its own S9.
- proof kind: regression, red first on a scratch copy of main, with two mutants (tick-start defender; frozen dead set).
- oracle source: ch02 "A kill is final within the tick" plus the sliding-hp sentence, Bible 01 Death Attribution, designer rulings b76411b5 and 3727871d.
- expected effect: hp 9 to 12 row ends as one DEFEAT in the same generation; a hostile dead this tick (or earlier in the pass) strikes nobody; no applied state with hp <= 0 and combat.alive.
- selected commands: pytest tests/unit/movement tests/unit/observability tests/unit/combat tests/mechanic_scenarios/test_conflict04_movement_layer.py tests/tools/test_generate_registry.py (marker filter: not slow and not extra_slow); mypy, make code-health, make import-contracts.
