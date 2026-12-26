---
status: active
layer: performance
authority: P2
audience: agent
tags: [performance, architecture, engine]
---

# Authoritative Pipeline Phase Inventory

Generated from commit `d37a140c1cc6ba1f97673ba0b5970bb6beefe759` by `tools/perf/phase_inventory.py`.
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

- `run_phase()` calls: **49**; distinct literal names: **49**; duplicate names: none
- dynamic-name calls: 0; conditional/loop calls: 0; feature-flagged calls: 12
- direct operations on `update` (not through `run_phase`): 9; direct class-method calls outside `run_phase`: 6

### 1.1 `run_phase()` calls in source order

| # | Phase name | Line | Feature flag | Dispatch | Conditional/loop |
|---|---|---|---|---|---|
| 1 | `trust_boundary` | 150 | - | AuthoritativeApplyPipeline._strip_untrusted_world_effects | no |
| 2 | `actor_validity` | 151 | - | AuthoritativeApplyPipeline._resolve_actor_validity | no |
| 3 | `memory_update` | 169 | ENABLE_MEMORY_UPDATE | MemoryUpdatePhase.apply | no |
| 4 | `known_places` | 178 | - | KnownPlacesPhase.apply | no |
| 5 | `habit_bias_action_style` | 189 | ENABLE_HABIT_BIAS_ACTION_STYLE | HabitBiasUpdatePhase.apply | no |
| 6 | `role_model_selection` | 202 | ENABLE_ROLE_MODEL_IMITATION | RoleModelSelectionPhase.apply | no |
| 7 | `self_model` | 212 | ENABLE_SELF_MODEL_COGNITION | SelfModelUpdatePhase.apply | no |
| 8 | `information_belief` | 221 | ENABLE_BELIEF_ASSIMILATION | InformationBeliefPhase.apply | no |
| 9 | `information_intent_execution` | 227 | ENABLE_INFORMATION_INTENT_EXECUTION | InformationIntentExecutionPhase.execute | no |
| 10 | `cooperation` | 237 | ENABLE_SOCIAL_COOPERATION | CooperationPhase.execute | no |
| 11 | `contracts` | 242 | - | AuthoritativeApplyPipeline._resolve_contract_expirations | no |
| 12 | `blacksmith` | 243 | - | BlacksmithSystem.enforce | no |
| 13 | `faction_awareness` | 258 | - | _SU_fa | no |
| 14 | `information_propagation` | 268 | ENABLE_INFORMATION_HUB_ACCUMULATION | _SU_ip | no |
| 15 | `diplomatic_transitions` | 299 | - | _SU_dt | no |
| 16 | `military_conflict` | 308 | - | MilitaryConflictPhase.execute | no |
| 17 | `action_routing` | 316 | - | AuthoritativeApplyPipeline._route_action_intent | no |
| 18 | `walk_ownership` | 317 | - | clear_orphaned_walks | no |
| 19 | `position_swaps` | 318 | - | AuthoritativeApplyPipeline._resolve_position_swaps | no |
| 20 | `movement_routing` | 319 | - | AuthoritativeApplyPipeline._route_movement_intent | no |
| 21 | `combat_engagement` | 339 | ENABLE_COMBAT_ENGAGEMENT | CombatEngagementPhase.apply | no |
| 22 | `danger_reports` | 341 | - | DangerReportPhase.apply | no |
| 23 | `interaction_routing` | 348 | - | AuthoritativeApplyPipeline._route_interaction_intent | no |
| 24 | `interaction_enforcement` | 349 | - | InteractionSystem.enforce | no |
| 25 | `building_sabotage` | 350 | - | BuildingSabotageSystem.resolve | no |
| 26 | `town_resolution` | 355 | - | TownResolutionSystem.resolve | no |
| 27 | `town_upkeep` | 356 | - | TownUpkeepSystem.resolve | no |
| 28 | `world_dynamics` | 359 | - | WorldDynamicsSystem.resolve_dynamics | no |
| 29 | `world_emergence` | 366 | ENABLE_WORLD_EMERGENCE | WorldEmergencePhase.execute | no |
| 30 | `quest_rewards` | 374 | - | AuthoritativeApplyPipeline._resolve_quest_rewards | no |
| 31 | `guild_visit` | 379 | ENABLE_GUILD_QUEST_GENERATION | GuildVisitPhase.resolve | no |
| 32 | `guild_join` | 381 | - | GuildJoinPhase.resolve | no |
| 33 | `shop` | 382 | - | ShopSystem.enforce | no |
| 34 | `paid_information` | 386 | - | PaidInformationTransactionSystem.enforce | no |
| 35 | `fight_record` | 390 | - | FightRecordPhase.resolve | no |
| 36 | `resource_transactions` | 392 | - | AuthoritativeApplyPipeline._resolve_resource_transactions | no |
| 37 | `evolution` | 396 | - | EvolutionSystem.evaluate | no |
| 38 | `progression_conversion` | 402 | ENABLE_PROGRESSION_EVOLUTION | ProgressionConversionPhase.execute | no |
| 39 | `strategic_intelligence` | 413 | - | StrategicIntelligenceSystem.fused_strategic_pass | no |
| 40 | `belief_staleness_decay` | 423 | - | BeliefCycleSystem.resolve_lead_staleness | no |
| 41 | `lead_contradiction` | 424 | - | AuthoritativeApplyPipeline._enforce_lead_contradiction | no |
| 42 | `near_death_hardening` | 425 | - | AuthoritativeApplyPipeline._apply_near_death_hardening | no |
| 43 | `occupancy_resolution` | 427 | - | AuthoritativeApplyPipeline._resolve_occupancy_conflicts | no |
| 44 | `lifecycle` | 429 | - | _resolve_death_transfers | no |
| 45 | `groups` | 431 | - | AuthoritativeApplyPipeline._resolve_groups | no |
| 46 | `clan_lifecycle` | 433 | - | AuthoritativeApplyPipeline._resolve_clan_lifecycle | no |
| 47 | `expired_offers` | 440 | - | ContractService.reap_expired_offers | no |
| 48 | `capacity_enforcement` | 442 | - | CapacityEnforcementPhase.enforce | no |
| 49 | `faction_sentiment` | 456 | - | _SU_fs | no |

### 1.2 Direct operations on `update` that do not go through `run_phase()`

Every assignment to the name `update` inside `refine` whose value contains no `run_phase()` call.
These are a separate counted unit: they transform the update between phases.

| # | Line | Statement | Operation | Conditional/loop |
|---|---|---|---|---|
| 1 | 64 | assign | `replace` | if@L63 |
| 2 | 66 | assign | `replace` | if@L65 |
| 3 | 115 | assign | `replace` | no |
| 4 | 346 | assign | `_publish_dirty_set` | no |
| 5 | 373 | assign | `update.replace` | no |
| 6 | 395 | assign | `update.replace` | no |
| 7 | 410 | assign | `update.replace` | no |
| 8 | 464 | assign | `update.replace` | no |
| 9 | 467 | assign | `update.replace` | if@L465 |

### 1.3 Direct class-method calls made by `refine()` outside `run_phase()`

Calls of the form `ClassName.method(...)` that sit outside every `run_phase()` call, lambda and
nested function. A structural heuristic: it finds services wired in directly, which a count of
`run_phase()` calls does not see. Not every hit is a phase.

| # | Line | Call | Conditional/loop |
|---|---|---|---|
| 1 | 79 | `OccupancySnapshot.from_state` | if@L78 |
| 2 | 111 | `StateUpdateCompactor.compact_with_metrics` | no |
| 3 | 250 | `FactionDecisionPhase.execute` | no |
| 4 | 358 | `EntityGenerator.for_state` | no |
| 5 | 454 | `FactionSentimentService.derive_from_bond_updates` | no |
| 6 | 455 | `FactionSentimentService.decay_stale_sentiments` | no |

## 2. Documented sources against the executable phases

| Source | Path | Stated count | Names listed | Executable phases with no entry | Entries matching no executable phase |
|---|---|---|---|---|---|
| authoritative_pipeline_md | `docs/engine/authoritative_pipeline.md` | - | 42 | `known_places`, `habit_bias_action_style`, `role_model_selection`, `information_propagation`, `danger_reports`, `fight_record`, `belief_staleness_decay`, `clan_lifecycle`, `faction_sentiment` | `gold_sink`, `active_contracts` |
| d19_domain_phase_inventory | `docs/audits/D19_domain_phase_inventory.md` | 38 | 36 | `memory_update`, `known_places`, `habit_bias_action_style`, `role_model_selection`, `information_intent_execution`, `information_propagation`, `walk_ownership`, `danger_reports`, `town_upkeep`, `guild_visit`, `guild_join`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `faction_sentiment` | `adventure_decision`, `gold_sink`, `active_contracts` |
| codex_generator_note | `tools/agent_orchestration_codex_adapter/generator.py` | - | 0 | n/a (count only) | n/a (count only) |
| subphase_domain_contracts_epic | `docs/plans/design_enhancement/subphase_domain_contracts_epic.md` | - | 0 | n/a (count only) | n/a (count only) |

Notes:

- `authoritative_pipeline_md`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `d19_domain_phase_inventory`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `codex_generator_note`: states a count only; no phase names to compare.
- `subphase_domain_contracts_epic`: states a count only; no phase names to compare.

## 3. Declarations against the executable phases

### 3.1 `PhaseDependencyGraph.PHASES` (32 names)

- In the pipeline but not in the graph: `known_places`, `habit_bias_action_style`, `role_model_selection`, `faction_awareness`, `information_propagation`, `diplomatic_transitions`, `military_conflict`, `walk_ownership`, `danger_reports`, `guild_visit`, `guild_join`, `paid_information`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `expired_offers`, `faction_sentiment`
- In the graph but not in the pipeline: `compactor`

### 3.2 `phase_domain_permissions.py`

- Granularity: TickPhase members (kernel phases), not refine() phases
- Keys: `INIT`, `SCHEDULING`, `COLLECTION`, `RESOLUTION`, `CLEANUP`, `ADVANCEMENT`, `PERSISTENCE`
- Pipeline phase names matching a key: none
- keys are kernel TickPhase members, a different counted unit from refine() phase names

