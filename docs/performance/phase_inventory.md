---
status: active
layer: performance
authority: P2
audience: agent
tags: [performance, architecture, engine]
---

# Authoritative Pipeline Phase Inventory

Generated from commit `84c9c0fd28e5266229f2fa8cd23e98954ca055f6` by `tools/perf/phase_inventory.py`.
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

- `run_phase()` calls: **46**; distinct literal names: **46**; duplicate names: none
- dynamic-name calls: 0; conditional/loop calls: 0; feature-flagged calls: 9
- direct operations on `update` (not through `run_phase`): 9; direct class-method calls outside `run_phase`: 6

### 1.1 `run_phase()` calls in source order

| # | Phase name | Line | Feature flag | Dispatch | Conditional/loop |
|---|---|---|---|---|---|
| 1 | `trust_boundary` | 150 | - | AuthoritativeApplyPipeline._strip_untrusted_world_effects | no |
| 2 | `actor_validity` | 151 | - | AuthoritativeApplyPipeline._resolve_actor_validity | no |
| 3 | `known_places` | 157 | - | KnownPlacesPhase.apply | no |
| 4 | `self_model` | 163 | ENABLE_SELF_MODEL_COGNITION | SelfModelUpdatePhase.apply | no |
| 5 | `information_belief` | 172 | ENABLE_BELIEF_ASSIMILATION | InformationBeliefPhase.apply | no |
| 6 | `information_intent_execution` | 178 | ENABLE_INFORMATION_INTENT_EXECUTION | InformationIntentExecutionPhase.execute | no |
| 7 | `cooperation` | 188 | ENABLE_SOCIAL_COOPERATION | CooperationPhase.execute | no |
| 8 | `contracts` | 193 | - | AuthoritativeApplyPipeline._resolve_contract_expirations | no |
| 9 | `blacksmith` | 194 | - | BlacksmithSystem.enforce | no |
| 10 | `faction_awareness` | 209 | - | _SU_fa | no |
| 11 | `information_propagation` | 219 | ENABLE_INFORMATION_HUB_ACCUMULATION | _SU_ip | no |
| 12 | `diplomatic_transitions` | 250 | - | _SU_dt | no |
| 13 | `military_conflict` | 259 | - | MilitaryConflictPhase.execute | no |
| 14 | `action_routing` | 267 | - | AuthoritativeApplyPipeline._route_action_intent | no |
| 15 | `walk_ownership` | 268 | - | clear_orphaned_walks | no |
| 16 | `position_swaps` | 269 | - | AuthoritativeApplyPipeline._resolve_position_swaps | no |
| 17 | `movement_routing` | 270 | - | AuthoritativeApplyPipeline._route_movement_intent | no |
| 18 | `combat_engagement` | 290 | ENABLE_COMBAT_ENGAGEMENT | CombatEngagementPhase.apply | no |
| 19 | `danger_reports` | 292 | - | DangerReportPhase.apply | no |
| 20 | `agreed_tasks` | 293 | - | AgreedTaskPhase.apply | no |
| 21 | `interaction_routing` | 300 | - | AuthoritativeApplyPipeline._route_interaction_intent | no |
| 22 | `building_sabotage` | 301 | - | BuildingSabotageSystem.resolve | no |
| 23 | `town_resolution` | 306 | - | TownResolutionSystem.resolve | no |
| 24 | `town_upkeep` | 307 | - | TownUpkeepSystem.resolve | no |
| 25 | `world_dynamics` | 310 | - | WorldDynamicsSystem.resolve_dynamics | no |
| 26 | `world_emergence` | 317 | ENABLE_WORLD_EMERGENCE | WorldEmergencePhase.execute | no |
| 27 | `quest_rewards` | 325 | - | AuthoritativeApplyPipeline._resolve_quest_rewards | no |
| 28 | `guild_visit` | 330 | ENABLE_GUILD_QUEST_GENERATION | GuildVisitPhase.resolve | no |
| 29 | `guild_join` | 332 | - | GuildJoinPhase.resolve | no |
| 30 | `shop` | 333 | - | ShopSystem.enforce | no |
| 31 | `paid_information` | 337 | - | PaidInformationTransactionSystem.enforce | no |
| 32 | `fight_record` | 341 | - | FightRecordPhase.resolve | no |
| 33 | `resource_transactions` | 343 | - | AuthoritativeApplyPipeline._resolve_resource_transactions | no |
| 34 | `evolution` | 347 | - | EvolutionSystem.evaluate | no |
| 35 | `progression_conversion` | 353 | ENABLE_PROGRESSION_EVOLUTION | ProgressionConversionPhase.execute | no |
| 36 | `strategic_intelligence` | 364 | - | let_go_of_dropped_rests | no |
| 37 | `belief_staleness_decay` | 374 | - | BeliefCycleSystem.resolve_lead_staleness | no |
| 38 | `lead_contradiction` | 375 | - | AuthoritativeApplyPipeline._enforce_lead_contradiction | no |
| 39 | `near_death_hardening` | 376 | - | AuthoritativeApplyPipeline._apply_near_death_hardening | no |
| 40 | `occupancy_resolution` | 378 | - | AuthoritativeApplyPipeline._resolve_occupancy_conflicts | no |
| 41 | `lifecycle` | 380 | - | _resolve_death_transfers | no |
| 42 | `groups` | 382 | - | AuthoritativeApplyPipeline._resolve_groups | no |
| 43 | `clan_lifecycle` | 384 | - | AuthoritativeApplyPipeline._resolve_clan_lifecycle | no |
| 44 | `expired_offers` | 391 | - | ContractService.reap_expired_offers | no |
| 45 | `capacity_enforcement` | 393 | - | CapacityEnforcementPhase.enforce | no |
| 46 | `faction_sentiment` | 407 | - | _SU_fs | no |

### 1.2 Direct operations on `update` that do not go through `run_phase()`

Every assignment to the name `update` inside `refine` whose value contains no `run_phase()` call.
These are a separate counted unit: they transform the update between phases.

| # | Line | Statement | Operation | Conditional/loop |
|---|---|---|---|---|
| 1 | 64 | assign | `replace` | if@L63 |
| 2 | 66 | assign | `replace` | if@L65 |
| 3 | 115 | assign | `replace` | no |
| 4 | 298 | assign | `_publish_dirty_set` | no |
| 5 | 324 | assign | `update.replace` | no |
| 6 | 346 | assign | `update.replace` | no |
| 7 | 361 | assign | `update.replace` | no |
| 8 | 415 | assign | `update.replace` | no |
| 9 | 418 | assign | `update.replace` | if@L416 |

### 1.3 Direct class-method calls made by `refine()` outside `run_phase()`

Calls of the form `ClassName.method(...)` that sit outside every `run_phase()` call, lambda and
nested function. A structural heuristic: it finds services wired in directly, which a count of
`run_phase()` calls does not see. Not every hit is a phase.

| # | Line | Call | Conditional/loop |
|---|---|---|---|
| 1 | 79 | `OccupancySnapshot.from_state` | if@L78 |
| 2 | 111 | `StateUpdateCompactor.compact_with_metrics` | no |
| 3 | 201 | `FactionDecisionPhase.execute` | no |
| 4 | 309 | `EntityGenerator.for_state` | no |
| 5 | 405 | `FactionSentimentService.derive_from_bond_updates` | no |
| 6 | 406 | `FactionSentimentService.decay_stale_sentiments` | no |

## 2. Documented sources against the executable phases

| Source | Path | Stated count | Names listed | Executable phases with no entry | Entries matching no executable phase |
|---|---|---|---|---|---|
| authoritative_pipeline_md | `docs/engine/authoritative_pipeline.md` | - | 40 | `known_places`, `information_propagation`, `danger_reports`, `agreed_tasks`, `fight_record`, `belief_staleness_decay`, `clan_lifecycle`, `faction_sentiment` | `gold_sink`, `active_contracts` |
| d19_domain_phase_inventory | `docs/audits/D19_domain_phase_inventory.md` | 38 | 36 | `known_places`, `information_intent_execution`, `information_propagation`, `walk_ownership`, `danger_reports`, `agreed_tasks`, `town_upkeep`, `guild_visit`, `guild_join`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `faction_sentiment` | `adventure_decision`, `interaction_enforcement`, `gold_sink`, `active_contracts` |
| codex_generator_note | `tools/agent_orchestration_codex_adapter/generator.py` | - | 0 | n/a (count only) | n/a (count only) |
| subphase_domain_contracts_epic | `docs/plans/design_enhancement/subphase_domain_contracts_epic.md` | - | 0 | n/a (count only) | n/a (count only) |

Notes:

- `authoritative_pipeline_md`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `d19_domain_phase_inventory`: order differs from the executable order for the shared names: no; duplicate entries: none.
- `codex_generator_note`: states a count only; no phase names to compare.
- `subphase_domain_contracts_epic`: states a count only; no phase names to compare.

## 3. Declarations against the executable phases

### 3.1 `PhaseDependencyGraph.PHASES` (30 names)

- In the pipeline but not in the graph: `known_places`, `faction_awareness`, `information_propagation`, `diplomatic_transitions`, `military_conflict`, `walk_ownership`, `danger_reports`, `agreed_tasks`, `guild_visit`, `guild_join`, `paid_information`, `fight_record`, `belief_staleness_decay`, `lead_contradiction`, `clan_lifecycle`, `expired_offers`, `faction_sentiment`
- In the graph but not in the pipeline: `compactor`

### 3.2 `phase_domain_permissions.py`

- Granularity: TickPhase members (kernel phases), not refine() phases
- Keys: `INIT`, `SCHEDULING`, `COLLECTION`, `RESOLUTION`, `CLEANUP`, `ADVANCEMENT`, `PERSISTENCE`
- Pipeline phase names matching a key: none
- keys are kernel TickPhase members, a different counted unit from refine() phase names

