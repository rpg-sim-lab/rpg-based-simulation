---
status: draft
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA
artifact_type: investigation
---
# Red-first table (written before any run; nothing run; plan 04841d62, test plan fa66e71f)
Executed on main earlier (lane A, b7ae07560) = E; every other main cell is a PREDICTION by reading apply.py:652-706 (any identity update gets evolution_level_set from EvolutionSystem; any stats-dirty cause then refills). A result that differs from its cell = STOP to the designer.
After the fix every row below reads "no refill" except the positive rows (P) which read "refill, as main".
| id | file::test | route | main (E = executed, P = prediction) | after fix | red on main? |
|---|---|---|---|---|---|
| 1 A' | scenario::test_A_prime | real tick, local+worker | E hp 100 (max), stamina 100 | hp 50 unchanged, stamina = C' same route (47.0 on b602b8305), XP 10, wear 99.0 | red |
| 2 B' | scenario::test_B_prime | real, both | hp 50, stamina 47.0 (read by red_first.out 12680996 on b602b8305; the 42 executed earlier is pre-strip b7ae07560) | same | green control |
| 3 C' | scenario::test_C_prime | real, both | hp 50, stamina 47.0 (as B'; 42 pre-strip b7ae07560) | same | green control |
| 4 D' | scenario::test_D_prime | real, both | E level 2, hp = new max, stamina 100 | same | green positive |
| 9/S | scenario::test_S | real, both | P stamina 100 (E S1: 100 vs 52), hp max | stamina = one drain, hp not max | red |
| 10 AP | scenario::test_AP | real, both | P hp max, stamina max | hp <= before+11, stamina < max | red |
| 1d kill XP + wear | unit::test_kill_xp_via_identity_with_weapon_wear | direct | P refill | none | red |
| 6 quest XP + equipment | unit::test_quest_xp_via_reward... | direct | P refill | none; XP kept | red |
| 5 XP + wound | unit::test_xp_with_a_wound... | direct | P refill | none | red |
| P4 XP + attributes | unit::test_xp_with_an_attribute_change | direct | P refill | none | red |
| cooldown + wear | unit::test_landed_skill_cooldown_direct | direct | P refill | none | red |
| role + equipment | unit::test_role_change_direct | direct | P refill | none | red |
| recipe + wound | unit::test_recipe_learned_direct | direct | P refill | none | red |
| territory + wear | unit::test_territory_maturity_direct | direct (flag OFF in gate worlds) | P refill | none | red |
| wound + identity | unit::test_wound_with_a_bare_identity_update_direct | direct | P refill | none | red |
| controls x4 | unit::test_control_an_identity_update_with_no_stats_dirty_cause | direct | P no refill (stats_dirty False) | same | green |
| 14 x4 | unit::test_direct_a_dirty_test_identity_field... (learned_skills, class_id_set, traits_add, breakthroughs_add) | direct, hand-made | P refill (setup values hand-picked: a bad class/trait/breakthrough id = NOT PRODUCED, a STOP) | none | red |
| 4u | unit::test_a_real_level_rise_through_evolution | direct | P level 2, refill | same | green positive |
| 13 | unit::test_clause_two_a_reward_level_rise | ApplyPath only | P refill (clause 2) | same | green positive |
| 7 | unit::test_an_already_full_body_is_unchanged | direct | P unchanged | same | green |
| 12a | unit::test_an_ap_spend_adds_its_own_hp_delta | direct | P refill | hp = min(max, 10+10), stamina 30 | red |
| 12b | unit::test_a_max_hp_that_rises_with_no_hp_delta | direct | P refill | hp 10 | red |
Not tested (REPORTED / own job): a killer that dies in the same tick (class B); XP + wound at the REAL tick and quest XP + equipment at the REAL tick (no act stages the second hit or a quest completion beside the kill; direct rows carry them); the worker route for a direct row (the apply is the same function).
Mutant (own run, on a scratch archive): dropping the level test fails the red rows above.
Food: the change touches only apply.py's hp/stamina refill, no hunger or eating code; the 11-19 hunger rows do not apply by reading. Whether M1 measurements leaned on the accidental stamina refill is not verified (plan 7).

Amended 2026-12-02 after the red-first run (red_first.out 12680996): 19 reds and 9 greens matched; B' and C' main stamina is 47.0, not 42 (42 was pre-strip). S gained a regen-equality precondition. A rerun needs a new S9.

Written at close: the 2026-12-02 run results are in the ticket and in refill_fix/red_first_rerun.out (43063c10); the numbers above are the pre-registered table, amended 2026-12-02 (B1: the 42 was pre-strip).
