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
| combat observation noise | `src/domains/combat_engagement/perception.py:97` | only the fear-avoidance branch (see below) |
| rising | `src/engine/risen.py:59,65` | a corpse whose profile can rise |
| births: chance, litter, genetics, newborn personality | `src/world/births.py:75,178,214,246` | an eligible mother; `src/entities/archetype_factory.py:225,246` |
| resource regrowth: whether and where | `src/world/ecology.py:122-129` | a region under its node target |
| spawn levels | `src/systems/world_systems/generator.py:92` (`seed + tick`), `:145-224` | a mid-run spawn (camps, bosses, calamity) |
| guild lead sample | `src/town/guild.py:85-86` | a guild visit (`ENABLE_GUILD_QUEST_GENERATION`) |
| coming-of-age role | `src/ai/coming_of_age.py:145-148` | a citizen child turning adult |

Not reached by the runtime seed: quest generation in `guild.py:121` (seeded `tick + entity id`); `QuestOpportunityGenerator.from_resource_depleted` /
`from_threat_signal` take `seed` and do not use it (`src/domains/world_emergence/services.py:185-258`).

Movement, task choice, engagement decisions, damage and needs contain no draw of their own. They differ across k only through the sites above.

## Side finding: the perception noise is off for normal decisions
`CombatEngagementDecisionService.evaluate` passes `state` to `OpponentPerceptionService.estimate` only in the fear-avoidance branch
(`src/domains/combat_engagement/service.py:39`); the normal path (`:58`) omits it, and `estimate` adds the noise only when `state` is given. In the branch that does
pass it the posture is fixed to AVOID. So the documented observation noise (Sec 13.9) does not reach a normal decision. Code read only; no behaviour change here.
`tests/` coverage of this wiring is not checked yet.

## Already seen in the kept rows (5f3a0d0f1, 81 keys x k=1..8)
End-state hashes (seed excluded): 57 keys have 8 distinct values, 10 keys have 1. `src/`, `data/`, `config/`, `uv.lock` are equal between 5f3a0d0f1 and c1cab82b8.

## Runtime evidence
Host job q13 (asked): per-tick hashes and per-site draw counts for all 648 cells. Results go here.
