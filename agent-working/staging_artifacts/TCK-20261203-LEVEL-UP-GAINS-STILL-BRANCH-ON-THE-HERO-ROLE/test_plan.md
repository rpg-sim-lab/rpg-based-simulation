---
status: active
layer: mechanics
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
date: 2026-12-24
tags: [progression]
---

# Test plan

## New tests
- T1 choice function: bravery 0, 0.1, 0.5, 0.9, 1 gives the table in plan.md; total always S+V+E; small wits and undeclared species give 5/5/2 at any bravery; inputs not mutated.
- T2 evolution phase: hero-role and monster-role bodies of one kind and bravery get the same attribute deltas; `unspent_ap_delta` 0; skills only for the hero role (stated as the remaining read).
- T3 three levels in one tick: 3 x the per-level split.
- T4 settings: weight loads from data and a changed weight changes the split; a weight outside [0, 1] is rejected.
- T5 `process_progression` adds XP and never levels; a reward applied through ApplyPath leaves level unchanged and the XP counted.
- T6 `level_up` event carries the split, bravery and `chose`; `level_growth` survives `IdentityUpdate.merge`.
- T7 (only if the builder fix is approved) each `EntityGenerator` spawn and the lab runner hero has the seeded bravery; same seed, same value.

## Real-kernel scenario (default flags), the designer's
Two human bodies, bravery 0.1 and 0.9, XP seeded just below the threshold, gain one level: same 12 points, 3/7/2 and 7/3/2.
Control: a wolf (small wits) at bravery 0.9 grows 5/5/2. How the last XP arrives (fight or quest reward) is settled at code time; it must come from the kernel, not an injected update.

## Expectations that move (RPG test expectations: covered by this dispatch)
- mechanic_scenarios/test_entity_role_level_up_branch_value_differential.py: vary species wits, not role.
- unit/progression/test_progression_settings_in_data.py: AP 7 and milestone rows; process_progression assert.
- unit/progression/test_level_up_keeps_kind.py: `unspent_ap_delta > 0`.
- unit/progression/test_level_up_and_stat_scaling.py (renamed by #1292): `unspent_ap > 0`, kind "HERO" undeclared.
- unit/progression/test_rpg_advancement.py: direct ApplyPath levelling (path B), level-99 cap row.
- unit/quest/test_progression_lifecycle.py, test_progression_regression.py: AP 5 and AP 55.
- test_rpg_math.py::test_level_up_mechanics: path B no longer levels.
Unaffected: test_evolution.py, test_leveling.py, test_recovery_gaps.py, test_allocate_ap_dormancy.py.
A body that is expected to choose must declare a species such as `human`.

## Scope before readiness
tests/unit/{progression,quest}, tests/mechanic_scenarios, every test naming a changed module or setting, tests/architecture, mypy, code-health gate. Host slot asked from rpg-planner first. CI, one independent review.
