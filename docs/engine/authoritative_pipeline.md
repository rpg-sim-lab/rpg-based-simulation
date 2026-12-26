---
status: active
layer: engine
authority: P1
audience: developer
---

# Authoritative Refinement Pipeline

> [!IMPORTANT]
> **The Singular Bottleneck Law**: All state transitions must pass through this pipeline. No system, worker, or external process may mutate the `AuthoritativeState` directly. All changes must be represented as a `StateUpdate` and refined through these refinement phases.

The `AuthoritativeApplyPipeline` ensures that concurrent "intents" from workers are resolved into a deterministic, causally-consistent state update.

## The Phases of Refinement

### Counted units (PERF-D6, approved 2026-10-03)

- A **refinement phase** is one `run_phase()` call in `AuthoritativeApplyPipeline.refine` (`src/engine/pipeline.py`), identified by its name literal. This document's table is about refinement phases.
- A **kernel phase** is a `TickPhase` member of the kernel loop (`docs/engine/kernel.md`). `src/engine/phase_domain_permissions.py` is keyed by kernel phases; it is a different unit with no name overlap.

Prose says which unit it means and does not state a refinement-phase count as a literal number: the count changes with RPG-core work (one phase was added between 2026-09-08 and 2026-10-02), so counts are generated, not handwritten. The generated list, with its differences from this table, is `docs/performance/phase_inventory.md` (`python3 tools/perf/phase_inventory.py --check docs/performance/phase_inventory.json` reports drift).

**This table has not been checked against the code.** The generated inventory shows that it lacks six executable refinement phases and lists one name (`active_contracts`) that matches no `run_phase()` call. Table rows are not hand-added or renamed to close that gap. When the typed phase catalog lands (`PERF-M3-T01`), `PhaseDependencyGraph.PHASES` in `src/engine/phase_graph.py` becomes the normative source: one typed entry per refinement phase in execution order, with a conformance test against the `run_phase()` calls, and this table is then generated from or checked against it. Today that catalog is partial (it declares fewer names than `refine` runs, and `should_run_phase()` returns `True` for a name it does not list).

Phase names in the table match `run_phase()` call identifiers in `src/engine/pipeline.py:refine()` only as far as the inventory above confirms. Phases may be skipped if their associated feature flag is disabled.

| # | Phase Name | Primary Responsibility |
| :--- | :--- | :--- |
| 1 | `trust_boundary` | Strips raw world-side effects from untrusted worker proposals (`RPG-AUTH-001`). |
| 2 | `actor_validity` | Rejects intents from dead, stunned, or incapacitated actors (`TOWN-001`). |
| 3 | `memory_update` | Enhanced RPG: updates causal/temporal/spatial memory from prior-tick trigger events (`ENABLE_MEMORY_UPDATE`). |
| 4 | `self_model` | Enhanced RPG: updates cognitive self-model (`ENABLE_SELF_MODEL_COGNITION`). |
| 5 | `information_belief` | Enhanced RPG: assimilates new information into entity belief state (`ENABLE_BELIEF_ASSIMILATION`). |
| 6 | `information_intent_execution` | Enhanced RPG: executes self-model query-routing intents via `ActionIntentAdapter.execute()` (`ENABLE_INFORMATION_INTENT_EXECUTION`). |
| 7 | `cooperation` | Enhanced RPG: resolves social cooperation contracts (`ENABLE_SOCIAL_COOPERATION`). |
| 8 | `contracts` | Expires stale social and legal contracts before system consumption. |
| 9 | `blacksmith` | Validates crafting/blacksmithing requirements and resource costs (`TOWN-155`). |
| 10 | `faction_awareness` | Updates faction tension from the prior tick's resource-related world events. |
| 11 | `diplomatic_transitions` | Resolves the diplomatic state machine and generates common-enemy alliance proposals (`E53Bc`/`E53Bd`). |
| 12 | `military_conflict` | Resolves military conflict outcomes between factions (`E53Ca`). |
| 13 | `action_routing` | Resolves combat, skills, and tactical ability interactions (`TOWN-149`). |
| 14 | `walk_ownership` | Clears a stored walk whose project kind the body no longer holds, unless it holds an intent; ends a held move for it. |
| 15 | `position_swaps` | Resolves adjacent position exchange contracts and mutual passing (`COMB-028`), only between two bodies that may both step. |
| 16 | `movement_routing` | Calculates movement steps, terrain costs, the pace of a body's held states (`src/engine/body_states.py`), and obstacle avoidance (`COMB-046`). |
| 17 | `combat_engagement` | Enhanced RPG: resolves full combat engagement sequences (`ENABLE_COMBAT_ENGAGEMENT`). |
| 18 | `interaction_routing` | Routes interaction intents to domain handlers (`TOWN-165`). |
| 19 | `interaction_enforcement` | Enforces harvesting, chest opening, and node usage rules. |
| 20 | `building_sabotage` | Resolves damage to buildings and town structures (`LEG-RPG-006`). |
| 21 | `town_resolution` | Town-territory pass: regional influence and the town-tile heal (`TOWN-147`). |
| 22 | `town_upkeep` | A town's debts, maintenance-shift count and treasury top-ups, every `period_ticks` of game time (`world/upkeep_settings.yaml`), whatever the run profile (`TOWN-207`, `TOWN-208`, `TOWN-210`). |
| 23 | `gold_sink` | Injects fee/tax intents on `INFLATION_SPIRAL` windows (`E33C`). |
| 24 | `world_dynamics` | Resolves world-wide generation, respawns, and weather effects (`INFRA-001`). |
| 25 | `world_emergence` | Enhanced RPG: emergent world events and narrative triggers (`ENABLE_WORLD_EMERGENCE`). |
| 26 | `quest_rewards` | Authoritatively delivers quest rewards and completion markers (`PROG-084`). |
| 27 | `guild_visit` | Enhanced RPG: guild-visit arrival detection and quest-project completion (`ENABLE_GUILD_QUEST_GENERATION`). |
| 28 | `guild_join` | Item 8 JOIN (`ORG-05`), unflagged: a body with an ACTIVE `guild_join` project within distance 1 of its guild hall opens a membership record; a member whose occupation no longer declares the guild leaves it; every open record of a dead body closes in the death tick. Emits typed `GuildUpdate`s only; `ApplyPath` is the only writer of `AuthoritativeState.guilds`. Never calls `GuildAction.visit` (the quest visit above is unchanged). |
| 29 | `shop` | Enforces shop prices and trade legality (`TOWN-166`). |
| 30 | `paid_information` | Injects paid-information-transaction intents before the resolver runs (`E42C`). |
| 31 | `resource_transactions` | Enforces resource conservation and atomic transaction integrity. |
| 32 | `evolution` | Applies entity evolution and stat boosts. |
| 33 | `progression_conversion` | Enhanced RPG: converts progression points to levels/skills (`ENABLE_PROGRESSION_EVOLUTION`). |
| 34 | `strategic_intelligence` | Updates strategic blockers, leads, and project markers (`STRAT-002`). |
| 35 | `lead_contradiction` | Detects world-state-inconsistent leads (depleted resource, dead person, absent object, inactive event) and marks them EXHAUSTED with provider reliability penalty (`E42D`; `TCK-20260824-LEAD-CONTRADICTION-WIRING`). |
| 36 | `near_death_hardening` | Finalizes near-death state and damage-mitigation logic (`COMB-121`). |
| 37 | `occupancy_resolution` | Resolves spatial occupancy conflicts between entities. |
| 38 | `lifecycle` | Commits death and lifecycle status changes. |
| 39 | `groups` | Updates group membership and party composition. |
| 40 | `active_contracts` | Enforces active social and economic contract obligations. |
| 41 | `expired_offers` | Clears stale trade and social offers past their TTL. Reaping an `OFFERED` `RECRUITMENT` contract also sets a `cooperation_offer_retry` cooldown (`current_tick + COOPERATION_OFFER_COOLDOWN_TICKS`, 15 ticks) on the proposing entity's `identity.cooldowns` (`ContractService.reap_expired_offers()`, `src/systems/social_systems/contracts.py`; see `docs/mechanics/04_strategic_cognition.md` §4). |
| 42 | `capacity_enforcement` | Final inventory and carrying-capacity enforcement pass. |

---

## Trust Boundary
**Logic ID**: `RPG-AUTH-001`  
**Responsibility**: Workers (LLMs/Systems) operate on snapshots and propose changes. This stage strips any "cheated" state changes (e.g., manually setting HP, adding Gold) and preserves only the core **Intents** (Navigation, Tasks, Interaction).
- **ENTITY_ACT proposals** (divergence 2.257): an act is built twice, as the worker's proposal on the tick-start state and again by the action routing on the sliding state. `Kernel._phase_resolution` reduces the proposal, before the kernel's own grief write and before this phase, to `ACT_PROPOSAL_KEPT_FIELDS` = `entity_id`, `task`, `navigation`, `interaction` (progress removed: `progress_delta = 0`; target removed, so only the routed act starts a gather), with `resource_transfers = []`; every other EntityUpdate field comes back as its default, so a field added later is dropped unless listed (`strip_act_proposal`, `src/engine/pipeline_phases/trust.py`; the kernel's one line in `Kernel._phase_resolution` is `trust.authoritative_result_update(result, tick)`, which strips a result whose work id is the ENTITY_ACT packet id of its own entity and returns every other result's update as the same object). Two later phases used to read what it removes: the action routing applied the proposal's transfers through its working body (removed on purpose: an act is judged on the body before its own proposal), and `actor_validity` reads the task and interaction to reject a blocked body (kept). The per-field table is in `agent-working/stored_artifacts/TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE/kept_dropped_table.md`.

## Actor Validity
**Logic ID**: `TOWN-001`  
**Responsibility**: Enforces the status of the actor.
- **Law**: Dead entities cannot move or act.
- **Law**: Stunned or Frozen entities are blocked from submission.
- **Law**: Sleeping entities are blocked from submission.
- **Auditability**: All rejections are recorded in `rejections_delta` for auditability.

## Action Routing (Combat)
**Logic ID**: `TOWN-149`, `COMB-001`  
**File**: `src/engine/pipeline_phases/actions.py`  
**Responsibility**: Routes combat intents through `SimulationDomainLogic`.
- **Causal Rule**: Uses "Sliding State". If Actor A kills Target T in this tick, Actor B (later in the queue) will see T as dead and cannot receive a kill reward.
- **A Killed Body Takes No Turn**: an actor that is dead in the sliding state is skipped before the legality check: its queued task is emptied and no rejection is recorded (Bible ch02, A Kill Is Final Within The Tick).
- **Rejection Keeps The Merge**: A rejected action (failed legality or readiness) or an action with no update for its own actor changes only that actor's task; every update already merged for it earlier in the pass (a kill, a hit) is kept (`intentional_divergences.md` §2.230).

## 🏃 Locomotion Routing
**Logic ID**: `COMB-046`  
**File**: `src/engine/pipeline_phases/movement.py`  
**Responsibility**: Resolves physical movement steps, terrain traversal costs, and dynamic collision avoidance.
- **Spatial Locomotion Indexing**: To prevent O(N) entity collection scans during collision and proximity checks, this stage queries the spatial grid (`grid.get_entities_in_radius`) to evaluate local obstacles and adjacent entity interactions in O(K) time where K is local density.
- **Killed This Tick**: A body whose update merged earlier this tick kills it (not alive or not active once applied) takes no move, so no second opportunity-attack kill and no second kill reward (divergence 2.231, `TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN`). The other later phases still read the tick-start snapshot.

## 🗺️ Ecological Dynamics
**Logic ID**: `INFRA-001`, `LEG-RPG-139`  
**File**: `src/engine/world_dynamics.py`  
**Responsibility**: Resolves macro-simulation laws.
- **Trauma Law**: Deaths increase regional trauma.
- **Sovereignty Law**: Influence shifts between Hero and Monster factions based on regional kills.
- **Births Law**: Every 30 ticks (absolute kernel tick), a mother eligible under her species' reproduction profile, with an eligible same-species mate in range, may bear one newborn at life stage CHILD, by the profile's chance per check, drawn from the run's seeded RNG. The step runs inside this phase, outside its 50-tick gate, and commits only typed updates (the newborn, its birth source, the parents' cooldowns and the mother's hunger cost, the region's birth count).

## 🧠 Cognitive Refinement
**Logic ID**: `STRAT-002`  
**File**: `src/systems/strategic_systems/intelligence.py`  
**Responsibility**: Updates the character's internal mental model.
- **Interruption Resistance**: Switching projects requires a score margin defined by `interruption_resistance * resistance_multiplier`.
- **Adjacent Phase**: The immediately following `lead_contradiction` phase (`E42D`) tests leads produced/refreshed here against current world state and marks the inconsistent ones EXHAUSTED — see `docs/mechanics/04_strategic_cognition.md` §3 for the mechanic itself.

---

## 🧪 Certification & Verification
Every phase is mapped to a specific test suite in `tests/engine/pipeline/`.
- **Proof of Determinism**: All phases must use the `StateUpdate.merge()` logic which is strictly additive or prefers "Authority" over "Proposal".
