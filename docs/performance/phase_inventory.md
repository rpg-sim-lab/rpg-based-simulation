---
status: active
layer: performance
authority: P2
audience: agent
tags: [performance, architecture, engine]
---

# Authoritative Pipeline Phase Inventory

Generated from commit `892b29aaaad3558e751292a75d1402d39e2044b9` by `tools/perf/phase_inventory.py`.
Regenerate with:

```
python3 tools/perf/phase_inventory.py --format md > docs/performance/phase_inventory.md
python3 tools/perf/phase_inventory.py --format json > docs/performance/phase_inventory.json
python3 tools/perf/phase_inventory.py --check docs/performance/phase_inventory.json
```

Evidence only (PA-05A, `TCK-20261003-PERF-PHASE-INVENTORY-SCRIPT`). This report states
discrepancies; it does not decide which count is right (PERF-D6) and edits no document.
Counts below are measured, not asserted anywhere in a test: `refine()` changes on purpose.

## 1. Executable inventory (`src/engine/pipeline.py::AuthoritativeApplyPipeline.refine`)

- `run_phase()` calls: **45**; distinct literal names: **45**; duplicate names: none
- dynamic-name calls: 0; conditional/loop calls: 0; feature-flagged calls: 12
- direct operations on `update` (not through `run_phase`): 9; direct class-method calls outside `run_phase`: 6

### 1.1 `run_phase()` calls in source order

| # | Phase name | Line | Feature flag | Dispatch | Conditional/loop |
|---|---|---|---|---|---|
| 1 | `trust_boundary` | 139 | - | AuthoritativeApplyPipeline._strip_untrusted_world_effects | no |
| 2 | `actor_validity` | 140 | - | AuthoritativeApplyPipeline._resolve_actor_validity | no |
| 3 | `memory_update` | 158 | ENABLE_MEMORY_UPDATE | MemoryUpdatePhase.apply | no |
| 4 | `known_places` | 170 | - | KnownPlacesPhase.apply | no |
| 5 | `habit_bias_action_style` | 181 | ENABLE_HABIT_BIAS_ACTION_STYLE | HabitBiasUpdatePhase.apply | no |
| 6 | `role_model_selection` | 194 | ENABLE_ROLE_MODEL_IMITATION | RoleModelSelectionPhase.apply | no |
| 7 | `self_model` | 204 | ENABLE_SELF_MODEL_COGNITION | SelfModelUpdatePhase.apply | no |
| 8 | `information_belief` | 213 | ENABLE_BELIEF_ASSIMILATION | InformationBeliefPhase.apply | no |
| 9 | `information_intent_execution` | 219 | ENABLE_INFORMATION_INTENT_EXECUTION | InformationIntentExecutionPhase.execute | no |
| 10 | `cooperation` | 229 | ENABLE_SOCIAL_COOPERATION | CooperationPhase.execute | no |
| 11 | `contracts` | 234 | - | AuthoritativeApplyPipeline._resolve_contract_expirations | no |
| 12 | `blacksmith` | 235 | - | BlacksmithSystem.enforce | no |
| 13 | `faction_awareness` | 250 | - | _SU_fa | no |
| 14 | `information_propagation` | 260 | ENABLE_INFORMATION_HUB_ACCUMULATION | _SU_ip | no |
| 15 | `diplomatic_transitions` | 291 | - | _SU_dt | no |
| 16 | `military_conflict` | 301 | - | MilitaryConflictPhase.execute | no |
| 17 | `action_routing` | 309 | - | AuthoritativeApplyPipeline._route_action_intent | no |
| 18 | `position_swaps` | 310 | - | AuthoritativeApplyPipeline._resolve_position_swaps | no |
| 19 | `movement_routing` | 311 | - | AuthoritativeApplyPipeline._route_movement_intent | no |
| 20 | `combat_engagement` | 332 | ENABLE_COMBAT_ENGAGEMENT | CombatEngagementPhase.apply | no |
| 21 | `interaction_routing` | 344 | - | AuthoritativeApplyPipeline._route_interaction_intent | no |
| 22 | `interaction_enforcement` | 345 | - | InteractionSystem.enforce | no |
| 23 | `building_sabotage` | 346 | - | BuildingSabotageSystem.resolve | no |
| 24 | `town_resolution` | 351 | - | TownResolutionSystem.resolve | no |
| 25 | `world_dynamics` | 354 | - | WorldDynamicsSystem.resolve_dynamics | no |
| 26 | `world_emergence` | 361 | ENABLE_WORLD_EMERGENCE | WorldEmergencePhase.execute | no |
| 27 | `quest_rewards` | 369 | - | AuthoritativeApplyPipeline._resolve_quest_rewards | no |
| 28 | `guild_visit` | 375 | ENABLE_GUILD_QUEST_GENERATION | GuildVisitPhase.resolve | no |
| 29 | `shop` | 377 | - | ShopSystem.enforce | no |
| 30 | `paid_information` | 381 | - | PaidInformationTransactionSystem.enforce | no |
| 31 | `fight_record` | 385 | - | FightRecordPhase.resolve | no |
| 32 | `resource_transactions` | 387 | - | AuthoritativeApplyPipeline._resolve_resource_transactions | no |
| 33 | `evolution` | 391 | - | EvolutionSystem.evaluate | no |
| 34 | `progression_conversion` | 397 | ENABLE_PROGRESSION_EVOLUTION | ProgressionConversionPhase.execute | no |
| 35 | `strategic_intelligence` | 408 | - | StrategicIntelligenceSystem.fused_strategic_pass | no |
| 36 | `belief_staleness_decay` | 418 | - | BeliefCycleSystem.resolve_lead_staleness | no |
| 37 | `lead_contradiction` | 419 | - | AuthoritativeApplyPipeline._enforce_lead_contradiction | no |
| 38 | `near_death_hardening` | 420 | - | AuthoritativeApplyPipeline._apply_near_death_hardening | no |
| 39 | `occupancy_resolution` | 422 | - | AuthoritativeApplyPipeline._resolve_occupancy_conflicts | no |
| 40 | `lifecycle` | 424 | - | _resolve_death_transfers | no |
| 41 | `groups` | 426 | - | AuthoritativeApplyPipeline._resolve_groups | no |
| 42 | `clan_lifecycle` | 428 | - | AuthoritativeApplyPipeline._resolve_clan_lifecycle | no |
| 43 | `expired_offers` | 435 | - | ContractService.reap_expired_offers | no |
| 44 | `capacity_enforcement` | 437 | - | CapacityEnforcementPhase.enforce | no |
| 45 | `faction_sentiment` | 451 | - | _SU_fs | no |

### 1.2 Direct operations on `update` that do not go through `run_phase()`

Every assignment to the name `update` inside `refine` whose value contains no `run_phase()` call.
These are a separate counted unit: they transform the update between phases.

| # | Line | Statement | Operation | Conditional/loop |
|---|---|---|---|---|
| 1 | 53 | assign | `replace` | if@L52 |
| 2 | 55 | assign | `replace` | if@L54 |
| 3 | 104 | assign | `replace` | no |
| 4 | 340 | assign | `update.replace` | no |
| 5 | 368 | assign | `update.replace` | no |
| 6 | 390 | assign | `update.replace` | no |
| 7 | 405 | assign | `update.replace` | no |
| 8 | 459 | assign | `update.replace` | no |
| 9 | 462 | assign | `update.replace` | if@L460 |

### 1.3 Direct class-method calls made by `refine()` outside `run_phase()`

Calls of the form `ClassName.method(...)` that sit outside every `run_phase()` call, lambda and
nested function. A structural heuristic: it finds services wired in directly, which a count of
`run_phase()` calls does not see. Not every hit is a phase.

| # | Line | Call | Conditional/loop |
|---|---|---|---|
| 1 | 68 | `OccupancySnapshot.from_state` | if@L67 |
| 2 | 100 | `StateUpdateCompactor.compact_with_metrics` | no |
| 3 | 242 | `FactionDecisionPhase.execute` | no |
| 4 | 353 | `EntityGenerator.for_state` | no |
| 5 | 449 | `FactionSentimentService.derive_from_bond_updates` | no |
| 6 | 450 | `FactionSentimentService.decay_stale_sentiments` | no |

## 2. Documented sources against the executable phases

| Source | Path | Stated count | Names listed | Executable phases with no entry | Entries matching no executable phase |
|---|---|---|---|---|---|
| authoritative_pipeline_md | `docs/engine/authoritative_pipeline.md` | - | 39 | `known_places`, `habit_bias_action_style`, `role_model_selection`, `information_propagation`, `fight_record`, `belief_staleness_decay`, `clan_lifecycle`, `faction_sentiment` | `gold_sink`, `active_contracts` |
| d19_domain_phase_inventory | `docs/audits/D19_domain_phase_inventory.md` | 38 | 36 | `memory_update`, `known_places`, `habit_bias_action_style`, `role_model_selection`, `information_intent_execution`, `information_propagation`, `guild_visit`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `faction_sentiment` | `adventure_decision`, `gold_sink`, `active_contracts` |
| codex_generator_note | `tools/agent_orchestration_codex_adapter/generator.py` | - | 0 | n/a (count only) | n/a (count only) |
| subphase_domain_contracts_epic | `docs/plans/design_enhancement/subphase_domain_contracts_epic.md` | - | 0 | n/a (count only) | n/a (count only) |

Notes:

- `authoritative_pipeline_md`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `d19_domain_phase_inventory`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `codex_generator_note`: states a count only; no phase names to compare.
- `subphase_domain_contracts_epic`: states a count only; no phase names to compare.

## 3. Declarations against the executable phases

### 3.1 `PhaseDependencyGraph.PHASES` (31 names)

- In the pipeline but not in the graph: `known_places`, `habit_bias_action_style`, `role_model_selection`, `faction_awareness`, `information_propagation`, `diplomatic_transitions`, `military_conflict`, `guild_visit`, `paid_information`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `expired_offers`, `faction_sentiment`
- In the graph but not in the pipeline: `compactor`

### 3.2 `phase_domain_permissions.py`

- Granularity: TickPhase members (kernel phases), not refine() phases
- Keys: `INIT`, `SCHEDULING`, `COLLECTION`, `RESOLUTION`, `CLEANUP`, `ADVANCEMENT`, `PERSISTENCE`
- Pipeline phase names matching a key: none
- keys are kernel TickPhase members, a different counted unit from refine() phase names

