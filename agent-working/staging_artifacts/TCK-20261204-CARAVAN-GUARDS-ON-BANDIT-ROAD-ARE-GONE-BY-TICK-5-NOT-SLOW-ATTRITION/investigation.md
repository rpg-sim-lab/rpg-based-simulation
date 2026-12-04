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
