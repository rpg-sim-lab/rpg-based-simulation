---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS
artifact_type: investigation
tags: [progression, calibration]
---

# Investigation: levelling pace after step 2 (levelling step 3)

Read on main a0f5e471b4843b6ac92ef99fe46cbc95238c6738. Plan-stage only: no run was made for this file. Labels: INSPECTED = read in source or a file;
EXECUTED = from a run's output (cited by sha); ARITHMETIC = computed from inspected values.

Context scan: search_docs ("levelling pace gate worlds time to level 2 game day ticks XP curve calibration") surfaced Bible 01 (XP curve), the v1 disclosure
P1 ("Combat XP -> level-up is correct and rarely reached") and the SimQ time-gate calibration tickets; no earlier pace-tuning ticket exists. graphify could
not run in the worktree (no graph; worktrees read the main checkout's graph).

## F1. The game day is 2400 ticks (INSPECTED)
src/core/calendar.py:10 `TICKS_PER_DAY = 2400`. A gate run (5000 t) is 2.08 days. The ticket's "about 2500" is replaced by 2400.
Flag (not this ticket's): TICKS_PER_DAY is a simulation setting held in src, not data.

## F2. XP is spent at each level; the cumulative cost (INSPECTED, ARITHMETIC)
src/engine/evolution.py:60-67 subtracts each level's requirement from the points and loops (several levels in one tick, cap 100). Requirement =
int(xp_curve_base x level ** xp_curve_exponent) = 100, 282, 519, 800 for levels 1-4, so reaching levels 2/3/4/5 takes 100 / 382 / 901 / 1701 combat XP
(before the well-rested x1.5, which multiplies a grant when `biological.well_rested_until >= tick`, evolution.py:45-47).

## F3. The level factor makes each later level much slower (ARITHMETIC; to be confirmed by I0)
src/progression/combat_xp.py: factor = clamp(opp_level / own_level, 0.25, 3.0) x band term. Against level-1 opponents a level-L body earns 1/L of a level-1
body's XP. At a steady fight rate the time to reach level 2/3/4/5 is in the ratio 1 : 6.6 : 22 : 54 with the current curve (exponent 1.5). For other
exponents (same factor): exponent 1.0 gives 1 : 5 : 14; 0.5 gives 1 : 3.8 : 9.0; 0 gives 1 : 3 : 6. With level_factor_min 1.0 and exponent 0 it is 1 : 2 : 3.
The owner's target read as "level 2 at about 2400 and level 3-4 by 5000" needs at most 2.08, so it is not reachable with the current shape; read as
"level 2 within 1 day" it is (level 2 by about t750 gives level 3 by t5000). This is decision D1 in plan.md. Real fight rates are not steady: bodies fight
other levelled bodies, die, or stop fighting, so I0 measures the actual ratio per active fighter.

## F4. What step 2 measured, one cell only (EXECUTED; AC 6 rerun compare.out 53d8d1d517d19a30ee6bc11249038fead281d98327e7e949ad0e72a9e9bd0ab5)
crowded_frontier s43, 5000 t, branch b0b6e3105 (code identical to main a0f5e471b): fought 38; fighting survivors 8, all 8 with XP; FIGHT_XP 147 grants /
1003 XP; KILL_REWARD 30 / 288; combat XP of fighting survivors: median 77.5, max 251; level rises 3, all 1 -> 2, at t962 (e30), t2157 (e39), t3012 (e1);
nobody at level 3 (251 < 382). So on this cell the top body is at level 2 within half a day and short of level 3 by 131 XP at the end.

## F5. The pace before fight XP (EXECUTED, earlier; trace v3 on 848448ed3; the designer's pace read e3f3b1a7...)
Over the 15 cells: 3 rises, all the same crowded goblin leader (e30, 9-15 kills); 199 of 247 alive bodies (80.6%) had 0 points; none had 100+. Kill XP only.

## F6. The designer's open unknowns (INSPECTED; design read d76a8c28f9402197c843fc80ca3d283ce8417ae08cb97b31e88d225556c8172d section 4)
- The fights-survived count per body was never measured (v3 counted kills), so fight_xp_base is the weakest guess.
- fight_quiet_ticks (30) needs the gap between consecutive blows inside one fight; ATTACK_READINESS_COST against readiness_speed suggests a few ticks per
  blow, not checked. Step 3's first read gives both distributions before tuning.
- Arithmetic there: level 1, same band: a won 1-on-1 with a kill = 5 + 10 = 15; a survived fight without a kill = 5. Level 2 = about 7 kills or 20 survived
  fights.

## F7. The gate cells and the gate baseline (INSPECTED)
- tests/simulation_quality/rpg_gate/config.yaml: worlds urban_political, frontier_living_world, crowded_frontier; seeds 42-46; 5000 ticks. The same 15 cells
  as trace v3 (/mnt/data2/rpg-measure/v3_trace_v3/chain_v3.sh, sha 3ee410a4...).
- Baseline tests/simulation_quality/rpg_gate/baselines/rpg_gate_v2.json: milestone M1, recorded 2026-11-17T01:57:07Z from main e72270894 (CI run 43895014837),
  stale after 2026-12-17; 274 metric rows (outcome and validity). Its only stop line is R2 (a kind extinct in all seeds). No row reads levels or XP directly;
  levels move outcomes through +20 HP and attribute gains per level (data/content/progression/progression_settings.yaml), so deaths and combat rows may move.

## F8. Tests that pin today's values (INSPECTED; grep over tests/, candidates for owner ask O1)
- tests/unit/progression/test_combat_xp.py:31 `(5, 30, 3, 10)`; L66-70 kill table 23 / 68 / 7 / 10 / 1; L91 16; L98 15; L105 (10, 5).
- tests/unit/progression/test_progression_settings_in_data.py:80 the same first-guess pin.
- tests/unit/combat/test_combat_reward_hardening.py:52, 64 (30); tests/unit/combat/test_kill_xp_sites.py:34, 66 (30); tests/unit/combat/test_rpg_core_recovery.py:40 (7).
- tests/mechanic_scenarios/test_evolution_xp_reward_value_differential.py:132, 149 (23, 68); test_same_tick_kill_survives_victim_action.py:65, 73 (23);
  test_xp_without_a_level_does_not_refill_through_the_real_tick.py:36 ((1, 7)).
- tests/fixtures/event_extractor_characterization/kernel_runs.jsonl: the three rows step 2's E3 regenerated (xp_granted 7 and 3, file lines 171, 193, 194).
- tests/unit/engine/test_fight_record.py: grant amounts in its close tests (to be listed from the chain; they read the data for some, literals for others).
The exact moved lines come from the chain on the final values, not from this grep.

## F9. Run cost (EXECUTED, earlier runs)
trace v3: 3.5-6 min per cell and 218M-427M of data/runs per cell (chain_v3.log); AC 6: 261M per cell, 0.042-0.052 s per tick on crowded s43. One 15-cell
iteration is therefore about 1-1.5 h and 4-6G; /mnt/data2 had 14G free at the end of step 2.

## F10. Dead bodies stay in the state (INSPECTED; answer to the kit's known limit)
The only removal path is StateUpdate.entities_remove, applied at src/engine/apply.py:290-294. Nothing in src fills it: src/core/updates.py:518/586/644 only
merges the two sides' removals, and the rest only read it (apply_plan.py:138/153, core/dirty.py:391, event_shapers.py:1158/1407, extraction/combat.py:129).
The one `replace(state, entities=...)` is the in-tick sliding copy (pipeline_phases/actions.py:234). So a body that dies keeps its entry; FightRecordPhase
clears its record that tick (no grant), and the kit counts the close as "death". event_shapers.py:1357's docstring ("dead entities are removed") is stale
(rpg-planner files a ticket; not edited here).

## F11. In-record blow gaps cannot show a split (INSPECTED; rpg-designer's review ab774e72, BLOCKER 1)
src/engine/pipeline_phases/fight_record.py: blows are routed before the close check, and a record closes once tick - last_blow_tick >= fight_quiet_ticks
with no blow that tick. So no gap inside one record exceeds fight_quiet_ticks, and a rule on in-record gaps can never fire. The quiet-window rule is
therefore recomputed from each body's raw blow stream (plan.md section 5 step 1).

## F12. The owner's wording (INSPECTED; review section 1)
The option text the owner picked says "within about 1 game day"; the ask file the owner read (L21) and the meaning on #1045 say "in about 1 game day". The
designer wrote the pace target before step 2's level factor existed, which is why its two halves now conflict (F3). D1 goes to the owner with (a), (c), (b).
