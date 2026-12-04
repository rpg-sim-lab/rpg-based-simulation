---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3
artifact_type: investigation
tags: [progression]
---

# Investigation: why urban_political's fighting is a short early burst

Read on main af27dfe22ad4c5093295518f0b53f8e0db5eb17e. Draft, plan stage. Labels:
- INSPECTED: read in source, world data or an output file.
- EXECUTED: from a run's output, cited by sha.
- ARITHMETIC: computed from inspected values.

The read-only S9 script (kit evidence/urban-fights-kit 287782d96, file sha256 fc191e89) has NOT run yet. Every per-cell claim below about opponents and timing is a hypothesis until it does.

## Context scan
- search_docs: the topic query surfaced AGENCY-07 (only a present threat decides flight), the D21 combat-legality bottleneck, and the spawner contract. No prior ticket covers urban fight supply.
- graphify: run from the main checkout, because the worktree has no graph. The query reached `WorldCompiler`, `LegalityServiceV2`, `tactical.py` and `safety_retreat_warranted`.

## What the evidence already says (EXECUTED by lane A, read by me)
Sources: tabulation.out 3b6d4e5b and breadth_info.out 83b7536e (i1), plus rpg-designer's urban read 5457c8b1.

| cell | fought | fights survived p90 / max | closes (opponents_gone / quiet / death) | re-opens |
|---|---|---|---|---|
| urban s42 | 26 | 3 / 4 | 26 / 10 / 11 | 3 |
| urban s43 | 16 | 2 / 2 | 16 / 2 / 5 | 0 |
| urban s44 | 29 | 3 / 4 | 22 / 14 / 18 | 2 |
| urban s45 | 27 | 3 / 5 | 20 / 13 / 16 | 7 |
| urban s46 | 24 | 3 / 4 | 18 / 14 / 14 | 3 |

- In crowded_frontier and frontier_living_world, the p90 is 4-10 and the max is 6-20. Quiet closes (body and opponent both alive, the fight lapses) dominate there: 26-109 per cell.
- In urban, `opponents_gone` is the largest close reason in 4 of 5 cells. Combat XP by the end of day 1 equals the final combat XP for every urban active fighter.
- Every urban fought body is `human` (s42 JSON, INSPECTED).
- In s42 every blow in the bodies read so far targets id 14, 16 or 17 (INSPECTED, a partial read).

## World data (INSPECTED: data/worlds/urban_political/resolved/world.resolved.yaml)
- **Populations** (30 bodies): 8 workers, 3+2 guards and 1 smith, all town_council; 1+2+6 merchants (merchant_league); 3 heroes (hero_guild); 4 bandit scouts (bandit_company, spawn region bandit_road).
- **No other supply of hostile bodies:**
  - no wild or creature population;
  - no lair or place that spawns;
  - no calamity or arrival rule;
  - only 3 regions: hometown, trading_hometown and bandit_road.
- **Compare the other gate worlds** (INSPECTED, resolved yaml):
  - crowded_frontier has the same 4 bandits, plus 9 goblins (goblin_warband) and 5 orc brutes (orc_clan).
  - frontier_living_world has the 4 bandits plus 9 goblins, 5 cave spiders, 6 undead sentinels, 5 wolves and 6 small plant-eaters.

## Id to faction mapping (INSPECTED in code, no compile run)
- **How the ids are assigned:**
  - The levelling kit builds its world through `rpg_gate_run.build_kernel` (tools/test_architecture/rpg_gate_run.py:60-61), which calls the classic `WorldCompiler.compile(spec, seed, context=context)`.
  - The compiler assigns ids 1, 2, 3… in `spec.entities` order, `count` per population, with no skip while the spawn region exists (src/worldbuilding/compiler.py:696-811). All 3 regions exist.
  - A body's faction is the population's own, overridden by `compile_context.entities[pop].legacy_faction`.
- **So the urban ids are:**
  - 1-8 workers
  - 9-11 hometown guards
  - 12 merchant
  - 13 smith
  - **14-17 the bandit scouts.** Their `legacy_faction` is 1, which is `Faction.MONSTER_HORDE` (src/core/enums.py:47-51), the only hostile value in this world.
  - 18-19 caravan merchants
  - 20-21 caravan guards
  - 22-24 heroes
  - 25-30 trading merchants
- Seed changes positions and personality, not id order.

## Leading hypothesis (H1) and alternatives
- **H1: urban's whole hostile pool is the 4 bandits, and nothing replaces them.**
  - The town converges on them early.
  - The bandits kill some early fighters; that would explain the 3 of 5 active-fighter deaths before about t600.
  - Once the bandits are dead, no legal hostile pair is left, so later fights are absent by world design, not blocked.
- **H2: later fights are blocked even though hostiles are alive.** Possible blockers: town safety, guard behaviour, lodging hiding a body, or perception range.
  - H2 is ruled out for a cell if no bandit is alive after the burst.
- **H3: some urban fights are town-on-town.**
  - Town-on-town fights are legal only through a recent hit; PREDATION does not apply among humans.
  - The script's most-struck list shows whether any non-bandit id is a frequent target.

## What the S9 read decides
- If, per cell, the most-struck ids are 14-17, all four are gone before the last blow, and almost no blows come after that, then H1 is shown for all 15 cells. That needs no simulation run.
- If any bandit is alive at the end of a cell and its own blows stopped early, then H2 needs a measured run. See the plan.

## Step A result (EXECUTED)
- **Run:** kit 287782d96, S9 #1045 7405761675. Output /mnt/data2/rpg-measure/urbanfights/i1_timeline.out, sha256 d4ce14123baf815e8d88c9a5d10d391d6568ceecdca02c622afa25e5c6b5d14f.
- **s42, s44 and s46: H1 shown.**
  - The top struck ids are the bandits 14-17, all gone by the cell's last blow (t391, t541 and t672).
  - There are 0 blows at or after t1200.
  - s44's last blow (t541) is on id 31, kind undead, added mid-run.
- **s45: H1 for bandits 14, 16 and 17**, gone by t596, with 0 blows at or after t1200.
  - Bandit 15 is absent from the .out.
  - rpg-planner's jq read of the i1 JSON shows id 15 alive at the end: opened 2, 4 blows from t19 to t85, then none.
- **s43: H2 open.**
  - Bandit 14 is alive at the end: opened 1, 4 blows from t66 to t83, then never engaged again (rpg-planner's jq read).
  - Bandit 17 lived until t1513, which gives 24 of 129 blows at or after t1200.
- **H3 is absent in every urban cell:** the top 3 struck are always bandits.
- **Comparison:**
  - crowded_frontier has 118-821 blows at or after t1200 per cell, its last blow at t3096-t4992, and goblin id 30 and the orcs alive all run.
  - frontier_living_world has 16, 260, 147, 222 and 33 blows (s42-s46); s42 and s46 are near-burst.
- **So H1 explains most of urban's early end, and H2 needs Step B.** In s43 and s45, a bandit survives its early fight and is never engaged again.
- **Side finding, out of this ticket's scope:**
  - The caravan guards (ids 20 and 21, spawned on bandit_road) are gone at t5 in 14 of 15 cells across all three worlds.
  - Filed by rpg-planner as TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION. Divergence 2.30 calls that hazard drain slow attrition.

## Step B result (EXECUTED)
- **Runs:**
  - Spy: kit 5ab33c28e, file ca1911c3, chain 6d7af058; S9 #1045 7405868033. Run on a fresh archive of af27dfe22, whose src and data equal i1's 8ffc250c2 (lead-verified).
  - Reader: kit 4e9ba16f0, file b4d34906; S9 #1045 7407632539. Output /mnt/data2/rpg-measure/urbanfights/spy_read.out, sha256 b1fe04a1739a76eb3c2498e6274c7976c7c522e74121969842c4f7a68ecadab0.
- **Determinism guard:** every bandit's blow ticks and gone tick equal i1's, in both cells (`i1_guard_all_match=True`).
- **H2 resolves to separation, not a block.**
  - **s43 bandit 14:** after its fight (t66-t83) it sits at about (70, 50) on bandit_road from t250 to about t4250, task ENTITY_ACT with no target. The nearest town_council, hero_guild or merchant_league body is 44-72 tiles away. From about t4500 it drifts into trading_hometown, still about 34 tiles from anyone.
  - **s45 bandit 15:** the same; after t85 it sits at (70, 50) to the end. Its nearest body is 44-70 tiles away.
  - In both cases no body is within 20 tiles in any sample after about t250.
- **Permission never blocked a fight.**
  - In every sample with a body within 20 tiles, the pair permission (`attack_allowed`) held.
  - The legality refusals were OUT_OF_RANGE and INSUFFICIENT_READINESS, the normal ones between blows.
- **The bandits that died walked into hometown.** The town converged on them there (nearest town_council 1 tile), and they died at t150-t1513.
- **Cause (AC1):**
  - Urban's hostile pool is 4 bandits, and nothing replaces them (H1).
  - The bandits that enter hometown die there by about t600.
  - A bandit that stays on bandit_road is never met again: no town body travels or patrols that stretch, and the bandit holds no target-seeking goal there (H2 as separation).
  - Nothing in perception, legality or permission blocks a fight.
- **Related mechanics (search_docs, INSPECTED):**
  - The global tick-cadence raid was retired (divergence 2.64).
  - Camp-based raids exist (docs/world/raid_boss_camp_contract.md); urban has no camp.

## Not yet known
- Why the 3 active fighters died (bandit blows or another cause). The JSON has blows per body; the kill attribution is in `xp.KILL_REWARD` of the killer.
- Whether a bandit that is still alive simply stays on bandit_road, out of everyone's reach.
