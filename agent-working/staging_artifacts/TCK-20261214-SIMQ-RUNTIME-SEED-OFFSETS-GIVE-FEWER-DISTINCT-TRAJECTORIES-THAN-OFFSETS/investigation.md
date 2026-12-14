---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
artifact_type: investigation
phase: inprogress
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Investigation

## What the offset changes
The spread kit (`tools/rpg_measure/single_trial_spread/perturb.py`, branch `evidence/survival-anchor-spread-kit`) compiles the world at the anchor seed and then
sets `state.seed = anchor + k`; `calibrate_simq` builds the kernel `DeterministicRNG(anchor + k)`. So compile-time draws (positions, personality, classes, resource
nodes: `src/worldbuilding/compiler.py`) do not move with k.

## Runtime draws the seed can reach (code read at 964f21737..c1cab82b8, `src/`)
The kernel's RNG object is used only for the run id (`src/engine/kernel.py:154,192` -> `src/engine/run_identity.py:26`). The executors accept it and do not draw from it.
`rng_checkpoint` holds stateful streams, and nothing calls `next_float` / `next_int`. Every simulation draw builds its own generator from `state.seed`:

| Draw | Site | When it can run |
|---|---|---|
| wander point | `src/engine/tactical_destinations.py:92-94` | only the anti-stalemate breaker (`src/engine/tactical.py:473-478`, `stale_ticks > 10`, not adjacent) |
| combat observation noise | `src/domains/combat_engagement/perception.py:97` | a witness to a real fight (`phase.py:217`), and the fear-avoidance branch (see below) |
| rising | `src/engine/risen.py:59,65` | a corpse whose profile can rise |
| births: chance, litter, genetics, newborn personality | `src/world/births.py:75,178,214,246` | an eligible mother; `src/entities/archetype_factory.py:225,246` |
| resource regrowth: whether and where | `src/world/ecology.py:122-129` | a region under its node target |
| spawn levels | `src/systems/world_systems/generator.py:92` (`seed + tick`), `:145-224` | a mid-run spawn (camps, bosses, calamity) |
| guild lead sample | `src/town/guild.py:85-86` | a guild visit (`ENABLE_GUILD_QUEST_GENERATION`) |
| coming-of-age role | `src/ai/coming_of_age.py:145-148` | a citizen child turning adult |

Not reached by the runtime seed: quest generation in `guild.py:121` (seeded `tick + entity id`); `QuestOpportunityGenerator.from_resource_depleted` /
`from_threat_signal` take `seed` and do not use it (`src/domains/world_emergence/services.py:185-258`).

Movement, task choice, engagement decisions, damage and needs contain no draw of their own. They differ across k only through the sites above.

## Side finding: a fresh look at an opponent carries no noise
`CombatEngagementDecisionService.evaluate` passes `state` to `OpponentPerceptionService.estimate` only in the fear-avoidance branch
(`src/domains/combat_engagement/service.py:39`); the normal path (`:58`) omits it, and `estimate` adds the noise only when `state` is given. The noise does reach
decisions another way: `src/domains/combat_engagement/phase.py:217` writes a noisy estimate into a witness's opponent memory, and `evaluate` blends that memory.
(A first version of this note said the noise never reaches a normal decision; the draw counts showed it wrong.) Code read only; no behaviour change here.
`tests/` coverage of this wiring is not checked.

## Already seen in the kept rows (5f3a0d0f1, 81 keys x k=1..8)
End-state hashes (seed excluded): 57 keys have 8 distinct values, 10 keys have 1. `src/`, `data/`, `config/`, `uv.lock` are equal between 5f3a0d0f1 and c1cab82b8.

## Runtime evidence
Host job q13, started by hand under rpg-planner's HOST GO, 2026-12-14, at 5f3a0d0f1: 648/648 cells rc 0, end-state hash equal to the kept row in 648/648.
Outputs `/mnt/data2/rpg-measure/offset-traj/1214-153449/` (`summary.txt` c3668b2a; `cells_out/per_key.tsv` 3852812c, `per_cell.tsv` d19c350d, `draws.tsv` bda0685f).

- Distinct body trajectories (positions, tasks, hp per tick) per key over 8 offsets: 1 for 52 keys, 2 for 5, 3 for 7, 4 for 7, 5 for 1, 6 for 6, 7 for 1, 8 for 2.
- First differing tick is mostly late: 91 and later on the frontier keys, 601 on the sandbox and unit-faction 1000t/2000t keys, 1711 on the dungeon-crawl 2000t keys.
  The earliest are `urban_political_seed123` 500t/1000t (21) and `frontier_living_world_seed123_200t` (23).
- One body trajectory does not mean one pillar vector: `crowded_frontier_seed42_200t` has 1 and 8, `frontier_extended_seed456_200t` 1 and 7,
  `simq_routing_test_seed456_500t` 1 and 6. Guild leads, resource regrowth and quests move with the seed without moving a body inside the horizon.
- Seeded draws that ran with k: guild lead sample, ecology regrowth, births (litter, genetics, newborn personality), rising, combat observation noise.
  Quest-generator draws are seeded `tick + entity id` and compile draws by the anchor, so neither moves with k.
- `draws.tsv` label caveat: at births, ecology and risen, `other` after tick 0 is the generator's seed (`state.seed + state.tick`); the spy compared it one tick off.

## The held cells
`held_join.sh` (73361eb1) under rpg-planner's HOST GO: `held_join.out` 859c31d7, `held_join.tsv` 9efaff27 (beside this file, with `per_key.tsv` and `draws.tsv`).

| Held cells | Total | One outcome over k1..k8 | 2 or more | Scored 0 of 8 | Scored 1-7 of 8 | Scored 8 of 8 |
|---|---|---|---|---|---|---|
| FACTION | 81 | 71 | 10 | 73 | 6 | 2 |
| Score / no-score flips | 22 | 16 | 6 | 4 | 5 | 13 |
| All | 103 | 87 | 16 | 77 | 11 | 15 |

FACTION was measured at 5f3a0d0f1, without #1128. No held cell's value differs between two offsets that share a body trajectory; other pillars do (see above).

## Recommendation
1. Keep the runtime-seed offsets and the mean over 8. Do not weight by distinct body trajectories: a body trajectory is not the pillar's sample (several one-trajectory keys give
   several pillar vectors), and removing repeats throws away how often each outcome happens.
2. Score the 87 one-outcome cells as ONE observation: anchor the measured value (score or no score), record that the offsets gave one outcome, and make no spread claim for it.
   Mean equals offset 0 and sd is 0, so "tolerance covers 3 sd" says nothing about these cells.
3. The 16 cells with two or more outcomes keep the offset distribution; record the scored count beside the distinct count. For the 11 that score in only 1 to 7 offsets,
   "score or no score" is decided by the min_events rule, so settle them after TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS.
4. Effect on the one re-anchor (#1093 7690021739, 7691408432): all 103 rows can be re-anchored by these rules without a new run of the offsets, unless the min_events change
   or a later src change moves the values.
5. Not for this re-anchor: perturbing earlier (initial positions) is the way to get real sensitivity on the short keys, but it changes compilation and so every anchor. It
   would be its own ticket.

Limit: one outcome over 8 offsets shows the runtime seed does not reach the value. It does not show the value is robust to other small changes of the world.
