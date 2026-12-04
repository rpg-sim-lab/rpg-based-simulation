---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL
artifact_type: test_plan
tags: [progression]
---

# Test plan: fight XP carries levelling, and the kill bonus becomes small

Two kinds of proof: unit tests for the src change (the cap and the trace), and the measurement (plan.md sections 1, 4, 6) for the values. Nothing here
has been run.

## 1. The measurement (ACs 1-3)
- T1-T5 judged by the extended tabulator (plan.md section 6) on the 15 gate cells, per iteration, under its own S9 and HOST GO.
- The selfcheck flips every band, including the four new checks (B2-T1, T2, T3, T5 recompute), on a control cut from a REAL cell JSON, before I1's
  result is read. A mutant that does not flip is a stop.

## 2. New unit tests (the src change)
In tests/unit/progression/test_combat_xp.py and tests/unit/content (settings), each deterministic, no world run:
1. **The cap applies:** a record whose factor sum is above the cap pays round(base x cap); one below it pays round(base x sum).
2. **A null cap is today:** with `fight_xp_max_factor_sum` None, fight_xp equals the uncapped formula on the same records (the revert proof).
3. **A cap above the largest possible sum is a no-op:** cap 27.0 (3 x 3.0 x 3.0 at the current clamps) equals the null cap on a 3-opponent,
   max-factor record.
4. **The grant carries the cap:** a FIGHT grant's `factor_sum_cap` is the cap in force; a KILL grant's is None; the kill bonus is never capped (a 9x
   kill factor pays kill_xp_bonus x 9).
5. **The trace recomputes with the cap:** for every grant, `amount == round_half_up(min(sum(t.base x lf x bf), cap x base))` (cap None: no min).
6. **Load-time validation:** the key is required (a catalog record without it fails its schema); a value <= 0 fails; null loads as None.
7. **Rounding unchanged:** a capped total of x.5 rounds up; a capped total above 0 pays at least 1.
- The correctness bar (tests/unit/progression/test_fight_xp_correctness_bar.py: no role or name reads in combat_xp.py) must stay green unchanged.

## 3. Expected expectation moves (each is an owner ask under Q2; listed now at the I1 first guesses 40 / 8 / cap 1.5 / quiet 40)
ARITHMETIC from step 3's formulas and the test fixtures as read in #1054; the final list is recomputed at the final values. "L1" means the body no longer
levels up, so step 3's added `evolution_level == 2` assertions (owner 7400822834 B (ii)) become false and need the owner too.
| test | now (25/50) | at I1 (40/8/1.5) |
|---|---|---|
| test_combat_xp.py:31 value pin | (25, 40, 3, 50) | (40, 40, 3, 8), plus the new key |
| test_combat_xp.py kill table | 113, 338, 33, 50, 6 | 18, 54, 5, 8, 1 |
| test_combat_xp.py fight grants (:91, :98, :105) | 81; 75; (50, 25) | 60 (capped); 60 (capped); (60, 40) |
| test_progression_settings_in_data.py value pin | (25, 40, 3, 50) | (40, 40, 3, 8), plus the new key |
| test_kill_xp_sites.py (:34, :46, :58, :66) | 150; [100]; [100]; 150 | 24; [16]; [16]; 24 |
| test_combat_reward_trace.py:130 | 150 | 24 |
| test_rpg_core_recovery.py (:40; quest) | 33; L2 with 50 | 5; L2 with 8 |
| test_fight_record.py (:142, :149, remainders) | 56; 94; 45/40/60 | 60; 60 (both capped); 55/50/70 |
| test_fight_record.py:215 trace recompute | sum formula | the capped formula: a logic change, owner ask |
| test_opportunity_hit_resolves_on_the_sliding_hp.py (7 ids) | 50 | 8 |
| test_xp_without_a_level_does_not_refill... :36 | (1, 33) | (1, 5) |
| test_evolution_xp_reward_value_differential.py | L2 with 13; L2 with 238 | 18 at L1; 54 at L1 |
| test_same_tick_kill_survives_victim_action.py | L2 with 13 | 18 at L1 |
| test_combat_reward_hardening.py (:52/:64; :88/:92) | L2 with 50; L2 with 0 | 24 at L1; 16 at L1 |
| test_combat_legality_matrix.py (C1, >= 20) | 100 | 16: red; the threshold is the owner's |
| test_resource_v2_boundary.py:213 | level x 50 | level x 8 |
| extractor characterization fixture | 4 rows at 25/50/40 | unknown: regen through its own path under an S9, rows counted |
| defeat corpus (seed 44, t400) | first DEFEAT t158 | unknown: the defeat-window read (plan.md section 8) |
- Not predictable now: any slow SimQ grade anchor, the frontier_extended s123 PROGRESSION grade.

## 4. The final chain (plan.md section 8)
- tests/unit, tests/integration, tests/mechanic_scenarios, tests/tools (not slow); the slow_xp set (slow); tests/architecture; mypy; code-health.
- Expect: green except the 9 known slow corpus reds (#1054's A/B, S9 #1045 7402871489) and the owner-approved moves. Any other red is a stop.
- The defeat-window and frontier_extended s123 reads are reported, not judged by the chain.

## 5. Not tested here
- Combat balance (out of scope). Urban fight count (its own ticket). The 3 extra_slow files with XP terms (tests/arena/test_arena_quests.py,
  tests/integration/world/test_long_run_stability.py, tests/regression/test_behavioral_5k.py): not run, as in #1054, and listed in the PR.
