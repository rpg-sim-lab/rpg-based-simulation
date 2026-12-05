---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION
artifact_type: investigation
tags: []
---

# Investigation: the caravan guards on bandit_road are gone by tick 5

Read on main e12635d2672879fe3800056652f9148139682bd0. Draft, plan stage. Labels:
- INSPECTED: read in source, data or an output file.
- EXECUTED: from a run's output, cited by sha.
- ARITHMETIC: computed from inspected values.

## Context scan
- **search_docs:**
  - divergence 2.30 (TCK-20260710-TOWN-COUNCIL-HAZARD-DA);
  - P2-Q in docs/plans/audit_fix_plan.md, an open design question about non-native factions in hazards;
  - 2.92 (ENV-08: settled land and the near edge of the wild carry no standing hazard).
- **graphify:** reaches `EnvironmentService.calculate_hazard_drain` (src/world/environment.py) and tests/mechanic_scenarios/test_hazard_same_tick_death_attribution.py.
- **2.30's stored artifacts:** investigation.md records the same drain formula as today, `int(hazard_level * (1 + calamity_intensity) * 10)` (line 42). The ruling's text calls the guards' exposure "slow attrition on a contested road over a long campaign". It gives no per-tick number and no HP.

## The hazard drain at today's values (INSPECTED and ARITHMETIC)
- **Drain formula:**
  - `calculate_hazard_drain` (src/world/environment.py:16-41): 0 if the body's faction lists the region's hazard_kind as an immunity; otherwise `int(hazard_level * (1 + calamity_intensity) * 10)`, times 1.5 under MIASMA.
- **Where it applies:**
  - It applies in `WorldDynamicsSystem.resolve_dynamics` (src/engine/world_dynamics.py:84-107) to every alive, active body in the region.
  - The world_dynamics phase is `must_run_every_tick=True` (src/engine/phase_graph.py:54), so the drain applies **every tick**.
- **bandit_road in all three gate worlds:** `hazard_level: 2.0`, `hazard_kind: NATURAL_TERRAIN` (each world's resolved yaml).
- **Immunities:**
  - town_council declares no hazard_immunities.
  - bandit_company and merchant_league declare `["NATURAL_TERRAIN"]` (data/content/social/factions.yaml, 2.30).
- **The guards:** `merchant_caravan_frontier_guard` has hp 120 / max_hp 120 in all three worlds' compile_context.json (jq read of the committed repo file).
- **So, with calamity_intensity 0** (not yet shown at t0-5):
  - the drain is int(2.0 × 10) = **20 HP per tick**;
  - 120 / 20 = **6 ticks**;
  - a guard that stays on bandit_road from tick 0 reaches 0 HP at the 6th application, which is tick 5 in the levelling kit's tick convention (ARITHMETIC).
- This matches the observed t5 exactly. It is not attrition: the guard's whole HP goes in 6 ticks.

## Guard and merchant fates in i1 (INSPECTED: jq read of the i1 JSONs; see the disclosure in the plan)
- Ids per the classic compile's order (INSPECTED): 18-19 caravan merchants (merchant_league), 20-21 caravan guards (town_council).
- **Guards gone at t5, with opened 0** (no fight record at all): most cells, all three worlds.
- **Exceptions:**
  - id 21 gone at **t3** in crowded_frontier s46 and frontier_living_world s46 (opened 0). That is faster than 6 applications; the cause is unknown.
  - id 20 opened 1 fight and was still gone at t5 in crowded s44, frontier s44 and urban s44.
  - frontier_living_world s42: id 20 gone at t42 (opened 0); id 21 lived to t2569 (opened 5).
  - urban_political s42: id 20 gone at t128 (opened 1); id 21 alive at the end.
- **Merchants** (immune to the hazard): gone at t32-t163 after 1-2 fights in all but 3 cells, which fits death in combat with the bandits beside them.
  - frontier s43 id 19 and urban s43 id 19 are alive at the end.
  - crowded s45 id 18 lived to t1270, and crowded s46 id 19 to t1550.

## Hypotheses, pre-registered for the S9 read (plan.md)
- **G1, hazard:**
  - each t5 loss has hazard as its decisive cause: outcome_kind HAZARD;
  - cumulative hazard_damage ≥ 120 by the loss;
  - no combat damage taken.
- **G2, combat:**
  - a terminal combat outcome (a bandit kill) decides it;
  - hazard is at most a contributor.
- **G3, mixed:** both hazard and combat damage before the loss. Kept separate because the hazard does not overwrite a terminal combat outcome (world_dynamics.py:94-99; TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND).
- **The t3 cases need their own reading:** for example, a combat hit before any fight record, or a calamity_intensity above 0.

## 2.30's premise (stated now, confirmed after the read)
- At today's values the exposure is not slow attrition: 20 HP per tick against 120 HP is a loss in 6 ticks for any town_council body that stays on bandit_road.
- The formula is unchanged since 2.30's own investigation, so the ruling's "slow attrition" premise did not hold when it was made either. That ruling had no per-tick number (INSPECTED).

## Step A result (EXECUTED)
- **Run:** kit evidence/caravan-guards-kit 9dd00c680 (trace 75f9acc3), chain 045378f5; S9 #1045 7407926419. It ran on a fresh archive of e12635d26, whose src and data equal i1's code.
- **Log:** /mnt/data2/rpg-measure/caravanguards/chain_guard_trace.log, sha256 198739c7deda815dfb2ba9339cb6091977d3f9f4b1389b5bd240fd30593fd770.
- **G1 for all 22 guards whose t0 tile resolves to bandit_road** (13 cells, all three worlds):
  - hp 120 to 0 over 6 ticks;
  - hazard sum 120, at 20 per tick from the formula;
  - other_damage 0;
  - calamity 0.0, and never off the road;
  - `DeathRecord(cause=HAZARD, tick=5, hazard_kind=NATURAL_TERRAIN)`.
- **Bandit hits:** in s44 of each world guard 20 was hit by bandit 15 (last_attacker_id=15), with other_damage still 0 and death cause HAZARD.
- **No G2 or G3 case.**
- **Untraced in v1:** 7 guards whose t0 tile, inside bandit_road's rectangle, resolves to another region by precedence (urban s42 ×2, frontier s42 ×2, crowded s45, crowded s46, frontier s43, s45, s46).

## Step A2 result (EXECUTED)
- **Run:** kit 900c22c87 (trace b37baeed: traced by road bounds at t0, not resolved region), chain v2 200df669 (v1 kept as chain_guard_trace.v1.sh); S9 #1045 7409960708.
- **Log:** chain_guard_trace_v2.log, sha256 7dc983093fcd6335b68782cbea576b025d153814dd0d300b33068b3b50e88573.
- **Coverage:** 30 escorts, all 15 cells. v1's 22 are reproduced unchanged.
- **P1 (precedence) for all 7 newly traced:**

| t0 tile | resolves to | hazard/tick | cells | outcome |
|---|---|---|---|---|
| (97, 55) | goblin_camp (3.0) | 30 | crowded s46 id 21, frontier s46 id 21 | HAZARD at **t3** (4 applications; the i1 t3 cases) |
| (95, 54) | goblin_camp (3.0) | 30 | crowded s45 id 20, frontier s45 id 20 | HAZARD at t5: one tick at 30 in goblin_camp, then onto bandit_road at 20 (per-tick rows below; the −10 is the 0-hp clamp) |
| (44, 60) | old_mine (2.0) | 20 | frontier s43 id 20 | HAZARD at t5 |
| (80, 42) | trading_hometown (0.0) | 0 | urban s42 id 20 | alive at t60, hp 120 (i1: died at t128 after a fight) |
| (80, 42) | trading_hometown (0.0) | 0 | frontier s42 id 20 | wanders into hazard; HAZARD at t42 (as in i1) |
| (57, 41) | trading_hometown (0.0) | 0 | urban s42 id 21, frontier s42 id 21 | hazard sum 100 by t60 from wandering, alive (hp 22) |

- **Same tiles in every world:** a seed puts the escort on the same tiles whatever the world, so only the winning region differs between worlds.

## Cause (AC1) and 2.30's premise (AC2)
- **Cause:** every lost escort was lost to the regional hazard alone (NATURAL_TERRAIN), applied every tick.
  - On bandit_road or old_mine (2.0): 20 per tick, 120 HP gone at t5.
  - On goblin_camp (3.0): 30 per tick, gone at t3.
  - Combat played no part: the 3 guards that were hit took no damage beyond the formula.
  - Only escorts whose tile resolves to trading_hometown (hazard 0) live past t5.
- **2.30's "slow attrition on a contested road over a long campaign" does not hold:**
  - 27 of 30 escorts died of hazard alone;
  - 26 of those 27 died by t5 (2 at t3), and the 27th at t42 after wandering off a hazard-free tile;
  - the formula is unchanged since the ruling.

## The two s45 goblin_camp starts that die at t5 (reconcile; EXECUTED, A2 JSON, covered by S9 7409960708)
Per tick, for crowded_frontier s45 id 20 and frontier_living_world s45 id 20. The rows are identical in both worlds.

| tick | position | region | hazard/tick | hp before → after | other_damage |
|---|---|---|---|---|---|
| 0 | (95, 54) | goblin_camp | 30 | 120 → 90 | 0 |
| 1 | (94, 54) | bandit_road | 20 | 90 → 70 | 0 |
| 2 | (94, 55) | bandit_road | 20 | 70 → 50 | 0 |
| 3 | (94, 56) | bandit_road | 20 | 50 → 30 | 0 |
| 4 | (93, 56) | bandit_road | 20 | 30 → 10 | 0 |
| 5 | (92, 56) | bandit_road | 20 | 10 → 0 | −10 |

- **Route:** the guard steps west out of goblin_camp on its first move, so it takes one 30 and then five 20s.
- **The −10 is not a heal.** At t5 the formula's 20 meets 10 hp, and `world_dynamics` clamps hp at 0 (`max(0, hp + hp_delta - hazard_dmg)`, src/engine/world_dynamics.py:92). So the recorded hazard sum (130) exceeds the hp lost (120) by the clamped 10.
- **The earlier "+10 heal" open item is withdrawn:** it was the kit's `other_damage` arithmetic meeting the 0-hp floor, not a heal. No P2 is left.
- The 4 goblin_camp starts are therefore:
  - 2 that stay in goblin_camp: 30 × 4 = 120, gone at t3;
  - 2 that step onto bandit_road after one tick: 30 + 20 × 5 ≥ 120, gone at t5.
