---
status: active
layer: performance
authority: P2
audience: agent
tags: [performance, architecture, engine]
---

# Authoritative Pipeline Phase Inventory

Generated from commit `39f9389fcc41b5acb7667da24220dc90b8097a1a` by `tools/perf/phase_inventory.py`.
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

- `run_phase()` calls: **47**; distinct literal names: **47**; duplicate names: none
- dynamic-name calls: 0; conditional/loop calls: 0; feature-flagged calls: 12
- direct operations on `update` (not through `run_phase`): 9; direct class-method calls outside `run_phase`: 6

### 1.1 `run_phase()` calls in source order

| # | Phase name | Line | Feature flag | Dispatch | Conditional/loop |
|---|---|---|---|---|---|
| 1 | `trust_boundary` | 145 | - | AuthoritativeApplyPipeline._strip_untrusted_world_effects | no |
| 2 | `actor_validity` | 146 | - | AuthoritativeApplyPipeline._resolve_actor_validity | no |
| 3 | `memory_update` | 164 | ENABLE_MEMORY_UPDATE | MemoryUpdatePhase.apply | no |
| 4 | `known_places` | 173 | - | KnownPlacesPhase.apply | no |
| 5 | `habit_bias_action_style` | 184 | ENABLE_HABIT_BIAS_ACTION_STYLE | HabitBiasUpdatePhase.apply | no |
| 6 | `role_model_selection` | 197 | ENABLE_ROLE_MODEL_IMITATION | RoleModelSelectionPhase.apply | no |
| 7 | `self_model` | 207 | ENABLE_SELF_MODEL_COGNITION | SelfModelUpdatePhase.apply | no |
| 8 | `information_belief` | 216 | ENABLE_BELIEF_ASSIMILATION | InformationBeliefPhase.apply | no |
| 9 | `information_intent_execution` | 222 | ENABLE_INFORMATION_INTENT_EXECUTION | InformationIntentExecutionPhase.execute | no |
| 10 | `cooperation` | 232 | ENABLE_SOCIAL_COOPERATION | CooperationPhase.execute | no |
| 11 | `contracts` | 237 | - | AuthoritativeApplyPipeline._resolve_contract_expirations | no |
| 12 | `blacksmith` | 238 | - | BlacksmithSystem.enforce | no |
| 13 | `faction_awareness` | 253 | - | _SU_fa | no |
| 14 | `information_propagation` | 263 | ENABLE_INFORMATION_HUB_ACCUMULATION | _SU_ip | no |
| 15 | `diplomatic_transitions` | 294 | - | _SU_dt | no |
| 16 | `military_conflict` | 304 | - | MilitaryConflictPhase.execute | no |
| 17 | `action_routing` | 312 | - | AuthoritativeApplyPipeline._route_action_intent | no |
| 18 | `position_swaps` | 313 | - | AuthoritativeApplyPipeline._resolve_position_swaps | no |
| 19 | `movement_routing` | 314 | - | AuthoritativeApplyPipeline._route_movement_intent | no |
| 20 | `combat_engagement` | 334 | ENABLE_COMBAT_ENGAGEMENT | CombatEngagementPhase.apply | no |
| 21 | `danger_reports` | 336 | - | DangerReportPhase.apply | no |
| 22 | `interaction_routing` | 347 | - | AuthoritativeApplyPipeline._route_interaction_intent | no |
| 23 | `interaction_enforcement` | 348 | - | InteractionSystem.enforce | no |
| 24 | `building_sabotage` | 349 | - | BuildingSabotageSystem.resolve | no |
| 25 | `town_resolution` | 354 | - | TownResolutionSystem.resolve | no |
| 26 | `world_dynamics` | 357 | - | WorldDynamicsSystem.resolve_dynamics | no |
| 27 | `world_emergence` | 364 | ENABLE_WORLD_EMERGENCE | WorldEmergencePhase.execute | no |
| 28 | `quest_rewards` | 372 | - | AuthoritativeApplyPipeline._resolve_quest_rewards | no |
| 29 | `guild_visit` | 377 | ENABLE_GUILD_QUEST_GENERATION | GuildVisitPhase.resolve | no |
| 30 | `guild_join` | 379 | - | GuildJoinPhase.resolve | no |
| 31 | `shop` | 380 | - | ShopSystem.enforce | no |
| 32 | `paid_information` | 384 | - | PaidInformationTransactionSystem.enforce | no |
| 33 | `fight_record` | 388 | - | FightRecordPhase.resolve | no |
| 34 | `resource_transactions` | 390 | - | AuthoritativeApplyPipeline._resolve_resource_transactions | no |
| 35 | `evolution` | 394 | - | EvolutionSystem.evaluate | no |
| 36 | `progression_conversion` | 400 | ENABLE_PROGRESSION_EVOLUTION | ProgressionConversionPhase.execute | no |
| 37 | `strategic_intelligence` | 411 | - | StrategicIntelligenceSystem.fused_strategic_pass | no |
| 38 | `belief_staleness_decay` | 421 | - | BeliefCycleSystem.resolve_lead_staleness | no |
| 39 | `lead_contradiction` | 422 | - | AuthoritativeApplyPipeline._enforce_lead_contradiction | no |
| 40 | `near_death_hardening` | 423 | - | AuthoritativeApplyPipeline._apply_near_death_hardening | no |
| 41 | `occupancy_resolution` | 425 | - | AuthoritativeApplyPipeline._resolve_occupancy_conflicts | no |
| 42 | `lifecycle` | 427 | - | _resolve_death_transfers | no |
| 43 | `groups` | 429 | - | AuthoritativeApplyPipeline._resolve_groups | no |
| 44 | `clan_lifecycle` | 431 | - | AuthoritativeApplyPipeline._resolve_clan_lifecycle | no |
| 45 | `expired_offers` | 438 | - | ContractService.reap_expired_offers | no |
| 46 | `capacity_enforcement` | 440 | - | CapacityEnforcementPhase.enforce | no |
| 47 | `faction_sentiment` | 454 | - | _SU_fs | no |

### 1.2 Direct operations on `update` that do not go through `run_phase()`

Every assignment to the name `update` inside `refine` whose value contains no `run_phase()` call.
These are a separate counted unit: they transform the update between phases.

| # | Line | Statement | Operation | Conditional/loop |
|---|---|---|---|---|
| 1 | 59 | assign | `replace` | if@L58 |
| 2 | 61 | assign | `replace` | if@L60 |
| 3 | 110 | assign | `replace` | no |
| 4 | 343 | assign | `update.replace` | no |
| 5 | 371 | assign | `update.replace` | no |
| 6 | 393 | assign | `update.replace` | no |
| 7 | 408 | assign | `update.replace` | no |
| 8 | 462 | assign | `update.replace` | no |
| 9 | 465 | assign | `update.replace` | if@L463 |

### 1.3 Direct class-method calls made by `refine()` outside `run_phase()`

Calls of the form `ClassName.method(...)` that sit outside every `run_phase()` call, lambda and
nested function. A structural heuristic: it finds services wired in directly, which a count of
`run_phase()` calls does not see. Not every hit is a phase.

| # | Line | Call | Conditional/loop |
|---|---|---|---|
| 1 | 74 | `OccupancySnapshot.from_state` | if@L73 |
| 2 | 106 | `StateUpdateCompactor.compact_with_metrics` | no |
| 3 | 245 | `FactionDecisionPhase.execute` | no |
| 4 | 356 | `EntityGenerator.for_state` | no |
| 5 | 452 | `FactionSentimentService.derive_from_bond_updates` | no |
| 6 | 453 | `FactionSentimentService.decay_stale_sentiments` | no |

## 2. Documented sources against the executable phases

| Source | Path | Stated count | Names listed | Executable phases with no entry | Entries matching no executable phase |
|---|---|---|---|---|---|
| authoritative_pipeline_md | `docs/engine/authoritative_pipeline.md` | - | 40 | `known_places`, `habit_bias_action_style`, `role_model_selection`, `information_propagation`, `danger_reports`, `fight_record`, `belief_staleness_decay`, `clan_lifecycle`, `faction_sentiment` | `gold_sink`, `active_contracts` |
| d19_domain_phase_inventory | `docs/audits/D19_domain_phase_inventory.md` | 38 | 36 | `memory_update`, `known_places`, `habit_bias_action_style`, `role_model_selection`, `information_intent_execution`, `information_propagation`, `danger_reports`, `guild_visit`, `guild_join`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `faction_sentiment` | `adventure_decision`, `gold_sink`, `active_contracts` |
| codex_generator_note | `tools/agent_orchestration_codex_adapter/generator.py` | - | 0 | n/a (count only) | n/a (count only) |
| subphase_domain_contracts_epic | `docs/plans/design_enhancement/subphase_domain_contracts_epic.md` | - | 0 | n/a (count only) | n/a (count only) |

Notes:

- `authoritative_pipeline_md`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `d19_domain_phase_inventory`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `codex_generator_note`: states a count only; no phase names to compare.
- `subphase_domain_contracts_epic`: states a count only; no phase names to compare.

## 3. Declarations against the executable phases

### 3.1 `PhaseDependencyGraph.PHASES` (31 names)

- In the pipeline but not in the graph: `known_places`, `habit_bias_action_style`, `role_model_selection`, `faction_awareness`, `information_propagation`, `diplomatic_transitions`, `military_conflict`, `danger_reports`, `guild_visit`, `guild_join`, `paid_information`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `expired_offers`, `faction_sentiment`
- In the graph but not in the pipeline: `compactor`

### 3.2 `phase_domain_permissions.py`

- Granularity: TickPhase members (kernel phases), not refine() phases
- Keys: `INIT`, `SCHEDULING`, `COLLECTION`, `RESOLUTION`, `CLEANUP`, `ADVANCEMENT`, `PERSISTENCE`
- Pipeline phase names matching a key: none
- keys are kernel TickPhase members, a different counted unit from refine() phase names

