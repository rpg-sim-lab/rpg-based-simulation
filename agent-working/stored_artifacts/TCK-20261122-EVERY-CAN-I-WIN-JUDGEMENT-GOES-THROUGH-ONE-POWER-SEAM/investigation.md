---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM
date: 2026-12-20
tags: [combat, cognition]
---

# Investigation: M1 item 2 PR2 (every can-I-win read goes through `judge_power`)

Base: origin/main debcc1822. Marks: **[I]** inspected in source, **[F]** inferred, not verified. Nothing was executed.

## Sources
Designer build order, rulings X1 (4938f97b) with amendment e976c259, PR1 rulings, final band cuts; kernel spec item 2; TCK-20261217 stored plan "PR2 open decisions"; rpg-planner dispatch, scope ruling and four designer conditions (2026-12-20).

## Reads that decide "can I win" or compare strength [I]
| # | site | reads today | feeds |
|---|---|---|---|
| R1 | `appraisal.can_overcome` | kind power band vs believed danger | PREDATION / WARY, so hunting, attack permission, feeding-kill, movement engaged tests |
| R2 | `tactical_threat.present_threat_terms` OUTMATCHED | `apparent_power` of hostiles and self | flight, retreat, work wake, rest safety |
| R3 | `perception.OpponentPerceptionService.estimate` | `apparent_power(target)` +15 armed, noise, memory blend | posture |
| R4 | `risk_evaluator` / `selector` | self (level x 20 + atk) / opponent (atk scale) | posture: two scales |
| R5 | `tactical.target_score` via `combat_capability_against` -> `CapabilityEstimateService` combat term | atk, def vs believed danger | focus-fire target choice |
| R6 | `tactical.target_score` tie-break | `h.combat.hp` raw | focus-fire target choice |

Not found by the designer's list: R6, and `select_best_target` (tactical.py:889, lowest hp; no production caller, pinned by test_target_selection_contract.py).

## Read and left (not a power comparison)
Outnumbered panic (head count, `cognition.py:137`); cooperation partner fit (candidate hp fraction under 0.4, visible condition); role-model pick (level, not a fight, flag OFF); `CombatReassessmentService` (no production caller, own hp only); faction `military_strength` (aggregate, not a body); own-hp thresholds; combat resolution, rewards and XP (not judgements).

## Layering [I]
`codebase/structure/importlinter.toml`: `src.domains` / `src.cognition` sit below `src.engine`. `judge_power` is in `src.engine`, so `combat_engagement` and `cognition` cannot call it. The engine already injects a protocol into the engagement phase (`EngagementCandidateSelector`).

## State threading [I]
`relation`, `appraise`, `perceived_hostile`, `attack_allowed` take `(night, tick)`, not state. `perceived_hostile` is called from `candidate_selector` (movement layer and scheduler wake, `when` tuple); `attack_allowed` from `legality.verify_attack_legality(..., state_or_context)`. [F] every caller has the state or a context holding `entities`; to verify first (`domain/combat_actions.py:57` passes `context`).

## Kill reward re-read (designer condition 3) [I]
`progression/combat_xp.py`: kill XP = bonus x level factor x band factor, the band being the KIND's `species.power`, never the individual's cut band. Level is paid once. Gold is `LVL x 5` on AOE kills only. PR2 changes no reward read, so nothing pays for level twice.

## TCK-20260915 (3x mismatch) [F, arithmetic only]
goblin_scout own band small (12.5), orc_warchief 40 = large: two bands, ratio 1.5^-2 = 0.44, death_risk 0.9, safety lock rejects; selector gives AVOID. Also holds on kind belief if the orc's believed danger is high. To confirm by test.

## Step-1 conditions (rpg-planner CODE GO, 2026-12-20): answered before step 1
[F] read in source; [I] inferred. Trace by an Explore subagent plus spot reads; no code or test run.

### (a) Context types reaching `verify_attack_legality` / `attack_allowed`
`attack_allowed` takes no context today (`night`, `tick`); its only production caller is `legality.py:303`. Two production types reach legality, and both satisfy `JudgementContext`:
- `AuthoritativeState` [F], including `readonly_view()` / `to_readonly()` and `replace()` copies: information intent (`information_intent_execution.py:60` `context=state`), movement opportunity attack (`movement.py:336` `resolve_move(state, ...)` -> `movement.py:159` `resolve_multi_attack` -> `combat.py:347`), action routing (`actions.py:251` sliding copy -> `:308`), local executor ACT (`executor.py:156`) and BRAIN (`executor.py:173` -> tactics), tactical objective.
- `WorkerPacket` [F] (concurrent executor): ACT `worker_logic.py:40`, BRAIN `worker_logic.py:48` -> tactics.
No dict, dataclass or other context class comes from `src/`. `context=None` is a default on the router and adapter; no production caller omits it [I]: attack skips legality on a falsy context (`combat_actions.py:56`), skill and AoE would raise `TypeError` (unchanged by this PR). One test double reaches legality without `world_time` (`test_perc02a_review_night_clock_and_lodging.py` `NoClock`) and already expects `TypeError` (grep and spot reads, not every call site).

### (b) Protocol fields
`JudgementContext`: `tick: int`, `world_time: int`, `entities: Mapping[int, EntityState]`. These are all that `judge_power`, `perceived_neighbours`, `relation` and `_reads_alike` read from the context [F]. `WorkerPacket` carries `tick` and `world_time` as fields and `entities` as a property over `all_entities`.
`spatial_grid` is NOT a member: `AuthoritativeState` has no such field. `DomainView._get_cached_spatial_grid` reads `_spatial_grid_cache` then `spatial_grid` by `getattr`, else builds from `entities`; the packet's `spatial_grid` is set by the executor (`executor.py:319`). The sliding copy in `actions.py` clears the cache after each update, so the grid does not go stale there [F]. The packet-vs-state test (step 1) compares `judge_power` results and `company_count` on a crowded scene.

### (c) Executors the gate worlds can reach: both
- Serial (`LocalSequentialExecutor`, context = state): `rpg_gate_run.build_kernel` injects it (`:64`); the kit's gate, pair, hunger and leash-twin arms all use `build_kernel`.
- Parallel (`ConcurrentExecutionAdapter`, context = packet): `Kernel` picks it when no executor is injected and `max_worker_count > 0` (`kernel.py:197-200`); the SimQ anchor arms do (`evaluate_simq` -> `calibrate_simq`, `PROD_SMALL`, `max_worker_count=2`).
So the step-1 equal-hash check and the kit run both arms: serial through `build_kernel`, and a parallel arm (the same cells without the injected executor). `tools.test_architecture.behaviour_kit` runs only the static checks; the cell arms are the hand scripts (`power-bands/behaviour_kit_v1.sh`).
