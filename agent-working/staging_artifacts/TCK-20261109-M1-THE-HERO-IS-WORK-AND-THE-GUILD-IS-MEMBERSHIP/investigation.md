---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP
artifact_type: investigation
tags: [faction, economy, social, world]
---

# Investigation — TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

Item 8 (decision 63): the hero is work, and the guild is a membership. Base: branch `rpg-ubuntu-item8-kernel-spec`, head `3bb24303d` (spec commit `2d941bd5f` on `150f27a67`). Every file:line below was read at `3bb24303d`. Nothing was run (a heavy measurement is live on this host): reads, grep, git and file-parsing Python only.

Sources: the kernel spec `docs/plans/systemic_world/m1_kernel_spec_item_8.md` (all of it); rulings #634 7738523355 and #634 7738824590 (both read with `gh api`); the R3 ticket `agent-working/tickets/todos/TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES.md`; "Item 6, stage R3" in `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md:289-306`. Context scan: `search_docs` (occupation trigger, coming of age, ch07 §7 guild intelligence) and `graphify query` (IdentityComponent, OccupationChangeGoalScorer, GuildVisitPhase, GuildNeedScorer, FactionSemanticsService) ran before any grep.

Binding constraints carried from the brief and rulings: stages 8a0, 8a, 8b, 8c, 8d, 8e (spec §4). 8c merges only after R3 removes the HERO movement priority and the hero-only tax. 8b merges after the ONE SimQ re-anchor. 8e after R2, R3 and item 7. Until the re-anchor merges, no item 8 stage touches movement, held-pursuit or combat files, `tests/simulation_quality/**` or `tests/simulation_quality/fixtures/grade_anchors.json`; a stage's own SimQ moves are re-pinned in its own PR, attributed (#715 6941107808). Behaviour PRs run the `@slow` tests of every touched test domain, at least `tests/mechanic_scenarios` (#1093 7709730784). Core mechanisms ship unflagged.

## Current Behavior

### Q1. R3 stage naming: which R3 step removes the movement priority and the hero-only tax

**R3 has no named sub-stages.** The R3 ticket's Scope is "1. inventory, 2. retire them in stages, 3. camp tether"; it names no stage. The kernel spec's R3 section (`m1_kernel_spec_items_2_6.md:289-306`) has four points; both privileges are bullets of **point 2 ("My category rulings for the rows already known")**:
- bullet 1, "Movement priority (legality.py:525, occupancy_snapshot.py:33; HERO 100, MONSTER 50): category 1, removed" (`:294`);
- bullet 3, "Hero-only tax and the conquered debuff (sovereignty :48, :82): category 1, removed" (`:296`).

So 8c cannot cite a named R3 stage today. **Proposed smallest split (for rpg-planner to rule): "R3a, the HERO privilege removals" = R3 point 2 bullets 1 and 3 only**, nothing else from R3:

| R3a row | file:line at 3bb24303d | live? |
|---|---|---|
| movement priority (fallback path) | `src/engine/legality.py:520-521` (`get_entity_priority`; R3 text says :525, line drift) | live: `src/engine/movement.py:330` compares priorities |
| movement priority (snapshot path) | `src/engine/occupancy_snapshot.py:33-36` (`OccupancySnapshot.from_state`) | live: `legality.py:516-517` reads it first |
| hero-only tax | `src/world/regional_sovereignty.py:48` (`process_taxation`) | **dead**: see below |
| conquered debuff | `src/world/regional_sovereignty.py:82` (and `:88` MONSTER_HORDE, which is R2's) | **dead** |

Finding: `RegionalSovereigntyService` has **no caller in `src/`** at this head (grep for `RegionalSovereigntyService`, `process_taxation`, `apply_sovereignty_debuffs` finds only its own file, a comment in `src/ai/goals/region_stabilization_scorer.py:28`, and tests: `tests/integration/world/test_regional_sovereignty.py`, the name-switch allowlist rows `tests/architecture/name_switch_allowlist.yaml:702-718`, and the true-map allowlist `tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py:183`). So removing the tax and debuff is behaviour-neutral in a run; only the movement priority changes play. Also note `process_taxation` writes `faction_{owner_faction_id}_gold` (`regional_sovereignty.py:72`), an int-keyed name that is not `treasury_key()`'s scheme (`src/core/treasury.py:23-25`): a second, dead treasury key spelling that R3a should delete with it.

Consequence for ordering: R3a's movement half edits `legality.py` and `occupancy_snapshot.py`, which are movement files, so **R3a itself is off-limits until the re-anchor**. 8c therefore waits for (re-anchor, then R3a). R3 is not dispatched (ruling 7738824590: "To get 8c sooner, ask rpg-planner to dispatch R3's privilege stages").

### Q2. G5 static check for 8a0: who relies on the 0 = HERO / HERO_GUILD default

The defaults: `IdentityComponent.role: int = 0 # EntityRole.HERO`, `faction: int = 0 # Faction.HERO_GUILD` (`src/core/state.py:598-599`); `EntityRole.HERO = 0` (`src/core/enums.py:7`), `Faction.HERO_GUILD = 0` (`src/core/enums.py:48`). A second hero-reading default sits beside them: `V2EntityBuilder.__init__` sets `self._kind = "hero"` and `self._identity = IdentityComponent()` (`src/core/builder.py:113, :115`); `identity(role=None, faction=None)` keeps the current value when an argument is None (`builder.py:202-250`).

Method: an AST scan of every `V2EntityBuilder(...)...build()` chain (union of the keywords of all `.identity(...)` calls in the chain) and every direct `IdentityComponent(...)` call. Scripts were scratch only.

**src/ builders that do not state role and/or faction:**

| site | missing | live world body? |
|---|---|---|
| `src/domains/campaigns/runner.py:49-66` (`SimulationAnalysisRunner._initial_state`, no custom state) | role and faction: actors are role 0 HERO, faction 0 HERO_GUILD, occupation "hero" | **no**: `SimulationAnalysisRunner` has no caller in `src/` or `tools/` |
| `src/domains/campaigns/state.py:212-213` (`EntityCarryForward.from_dict`: `d.get("role", 0)`, `d.get("faction", 0)`; dataclass defaults `:154-155`) | a carry-forward record without the keys reads as HERO / HERO_GUILD | campaign episodes only (survivor rebuild `survivor_rebuild.py:39-41` passes `cf.role`/`cf.faction` through); a legacy record is the only path |
| `src/certification/scenarios.py` chains at :21, :106, :118, :147, :158, :186, :197, :208, :239, :251, :262, :292 (faction stated, role defaulted = HERO, including goblin bodies at :118, :147, :208, :262) and :416, :437, :478 (both defaulted) | as listed | no (certification fixtures) |
| `src/testing/scenario_runner.py:56-61` | both | no (scenario harness; callers are tests) |
| `src/observability/readiness/harness.py:100` | both | no (readiness harness) |
| `src/perf/scenarios.py:339, :391` | `replace_identity` of an existing body (copies; fine) | no |
| `src/core/builder.py:115` | the default itself | n/a |

Every world build path states both: the classic compile (`src/worldbuilding/compiler.py:782-798`, role/faction from `get_role_enum`/`get_faction_enum` `:737-738`), `WorldEntitySpawner` (`src/worldassembly/entity_spawner.py:144-159`, profile's legacy role/faction), `ArchetypeEntityFactory` (`src/entities/archetype_factory.py:157-182`, `:229-236`), the generator (`src/systems/world_systems/generator.py:148-236`), bosses and camp spawns. **No live world body relies on the zero default.** Caveat: the legacy name mapping still makes a body a hero of the guild by spelling, not by default: `get_faction_enum` maps any id containing "HERO", "GUILD" or "VILLAGE" to `HERO_GUILD` (`compiler.py:80-82`, used when no context/catalog supplies a bucket), and `get_role_enum` maps "HERO" to `EntityRole.HERO` (`compiler.py:56-57`). Those are R2/8e rows (spec §6 "B"), not G5's, but a G5 static check that only looks for omitted keywords will not see them.

**tests/:** 1,274 builder chains in 449 test files leave role and/or faction to the default (1,041 both, 130 role only, 102 faction only, 1 `replace_identity`), plus 22 direct `IdentityComponent(...)` calls with neither (`tests/unit/social/test_town_contract.py` 5, `tests/integration/optimization/test_component_patch_apply_parity.py` 4, `tests/unit/core/test_occupation_field.py` 3, 10 more files). Densest directories: `unit/strategic` 191, `unit/social` 156, `unit/domains` 123, `unit/progression` 88, `unit/engine` 85, `unit/world` 71, `unit/resource` 59, `unit/movement` 50, `integration/kernel` 40. **Off-limits directories are among them**: `tests/unit/movement/` (e.g. `test_phase4_movement.py` 8, `test_arrival_never_fails.py` 7, `test_mob_leashing.py` 6), `tests/unit/tactical/` (`test_surv07_precedence_grid.py` 8), `tests/unit/combat/` (`test_tactical_legality.py` 5), and `tests/simulation_quality/` (`test_team_up_trust_gate_corpus.py` 4, `test_marriage_trust_gate_corpus.py` 4, 2 more). These bodies are HERO today, so they hold movement priority 100 in the movement tests.

So 8a0's code-side independence condition (spec §4 8a0: "independent if G5's static check finds no body that relies on the default") holds for live worlds. **But changing the default changes ~1,300 test fixtures**, some in movement/combat/SimQ test files that are off-limits until the re-anchor, and a fixture body that silently loses HERO also loses movement priority (an R3a behaviour). This is the same shape as `TCK-20261117-TEST-FIXTURES-DECLARE-A-SPECIES-THROUGH-A-HELPER-AND-THE-BUILDER-DEFAULT-GOES` (builder default kind "hero"; helper first, fixtures moved in stages, then the default goes). See Risks R1 for the options.

### Q3. Readers of the faction-relationship axes (8d, ruling finding 4)

Faction relationship rows load into `ContentRepository.faction_relationships` (schema `src/content/schema.py:330-334`: `relationship_model`, `axes: Dict[str, str]`). Every runtime reader:

| reader | what it reads | file:line |
|---|---|---|
| `RelationProjectionService.project_relation` | row existence, `axes["hostility"]` (`high`/`medium` -> enemy; `*_contextual` -> threat/enemy by context), `axes["territorial_conflict"] == "high_if_intruding"`; copies all axes into `RelationProjection.axes` | `src/content_semantics/relation.py:156-161, :201-221, :263-269` |
| `FactionSemanticsService` hostility check | row existence (`lookup.relationship(...) is None` with no perspective -> legacy fallback), then the projected label | `src/content_semantics/faction.py:201-224` |
| `LegalityServiceV2._declares` | row existence only (a row toward the target counts as "declared") | `src/engine/legality.py:225-228` |
| `RegionThreatClassifier` | projected label only | `src/world/region_threat_classifier.py:116-135` |
| quest target match (path 3) | projected label only | `src/engine/quests.py:120-143` |
| metadata presenter | `relationship_model` only | `src/api/presenters/metadata_presenter.py:85-93` |
| world assembly provenance | `relationship_model`, source/target | `src/worldassembly/resolver.py:614-627` |
| content validator / reference graph | axis ids exist in `relationship_axes` | `src/content/validator.py:419-440`, `src/content/reference_graph.py:100` |

**No reader in `src/` reads `fear`, `trust` or `resource_competition` from a faction relationship.** `RelationProjection.axes` carries them, and nothing reads `.axes` off a projection (grep `\.axes` outside `src/content/` and `relation.py`: none). The entity-level `fear` (`domains/emotion`, `domains/perception`), `trust` (`domains/information`, `strategy/leads.py`, `systems/social_systems/appraisal.py`, `strategic_systems/detour.py`) and SocialComponent trust are different fields. So the twin mismatch the spec found (§8: goblin->hero_guild fear high vs ->town_council medium; resource_competition medium vs high; merchant trust high vs medium) **changes no decision**. What dropping or re-keying rows can change: (a) row existence, through `_declares` and the faction.py fallback; (b) the hostility label (equal on every twin per spec §8); (c) the metadata presenter's relation list and provenance records (observability only). 8d's test plan pins (a) and (b).

### Q4. STRAT-243

`docs/parity_ledger/strategic_cognition.yaml:3050`, status `verified`, P1. Its `text` says "AdventureDecisionPhase.apply() eligibility filter enforces all four documented criteria: Role = EntityRole.HERO (0), ...". No class of that name is in `src/` (only comments: `src/ai/goals/adventure_scorer.py:14, :115, :118, :182`, `src/domains/adventure/service.py:184`, `src/observability/cognition/decision_trace_writer.py:9`, `src/systems/strategic_systems/intelligence.py:179`). The row's own `v2_evidence` addendum already records the deletion (TCK-20260811-DELETE-ADVENTURE-DECISION-PHASE) and says where the gates went; the `text` was never rewritten. Its `test_path` (`tests/unit/systems/test_spawn_lock_condition.py::TestLockHeldWhenThreatActive`, exists, class at `:189`) does not test adventure eligibility.

What it should cite: the generic alive/active gate in `evaluate_all_strategic_intents` (`src/systems/strategic_systems/intelligence.py:973`; the addendum's "~line 913" has drifted), project lock in `evaluate_project_switch()` (STRAT-236), and the eligibility predicate `_supports_adventure_routing` with `_resolve_cognition_profile_id`, whose tier-3 fallback is the HERO read (`src/ai/goals/adventure_scorer.py:63-66`). Test paths that do test it: `tests/unit/domains/adventure/test_eligibility_cognition_profile.py`, `tests/unit/ai/goals/test_adventure_goal_scorer.py`, `tests/unit/domains/adventure/test_delete_adventure_decision_phase_guards.py`.

Which stage: **R3** (the HERO fallback at `adventure_scorer.py:64-65` is R3's per ruling 7738523355, spec §6 row 1). Item 8 does not own it. The text fix is a stale-citation fix that can ride in whichever PR touches the row first; spec §7 assigns it to R3. Per ruling 7738824590 it is recorded here and not edited in the spec branch.

### Q5. 8b: buildings, the guild hall, the JOIN objective, C1, ClanState

**How modules declare buildings.** A module's `buildings:` count map (`data/content/world_modules/frontier_village_core.yaml:26-31`: `town_hall: 1`, `shop: 1`, ...). The resolver checks each key against the building catalog (`self.building_resolver.resolve(bld_id)`, `src/worldassembly/resolver.py:918-920`) and emits one `BuildingSpec(id=f"{prefix}{bld_type}_{n}", type=bld_type)` per count (`resolver.py:581-596`). The compiler places each in its region by `rng.get_int(Domain.WORLD, 0, next_building_id, ...)` and builds `BuildingState(kind=bld_spec.type, ...)` (`src/worldbuilding/compiler.py:661-694`, ids from 20000). `hero_adventurers.yaml` has no `buildings:` key today (`data/content/world_modules/hero_adventurers.yaml:1-25`).

**"guild" does not map to anything at build.** The building catalog `data/content/world/buildings.yaml` declares shop, town_hall, blacksmith, inn, watchtower, healer_hut, mine_entrance, shrine, mage_tower; **no "guild"**. So `guild: 1` in the module fails `building_resolver.resolve("guild")` until 8b adds a catalog entry. `BuildingState.kind` is the content id string (lowercase); there is **no `BuildingType` enum**: `src/town/buildings.py:11` is `BuildingRegistry.GUILD = "GUILD"`, an uppercase string constant of a registry that no runtime code uses (`BuildingRegistry` is referenced only in `src/content/matrix.py:396, :400` text). 8b should target the catalog id (e.g. `guild_hall`) via `nearest_building(state, pos, "<id>")`, which indexes `buildings_by_kind` by the same string (`src/engine/spatial_query.py:32-44`). The spec's "`BuildingType.GUILD`, `src/town/buildings.py:11`" is a naming slip (see Conflicts).

Layout effect: each new building takes an RNG draw keyed by its building id and claims a tile (`compiler.py:666-692`), and ids after it shift; entity placement avoids claimed tiles. So one hall per module world moves layouts in all 10 world files (9 worlds plus their `resolved/world.resolved.yaml` snapshots for `unit_information_density`, `unit_information_source`, `unit_selfmodel_pilot`, `unit_information_routing_pilot`). Upkeep: a functional building has `maintenance_shifts_needed` (catalog) and draws upkeep and maintenance shifts (Bible 03 :135), so a hall with `maintenance_shifts > 0` also moves coin and work.

**The guild visit path today.** `GuildNeedScorer.score` (`src/ai/goals/scorers.py:379-395`): returns 0 unless `state.feature_flags["ENABLE_GUILD_QUEST_GENERATION"] == "ON"` (`:381-382`, OFF fallback), needs project capacity, targets the nearest `town_hall` (`:389-390`), utility 25. Registered `GoalRegistry.register(GoalKind.GUILD, GuildNeedScorer())` (`src/ai/goals/__init__.py:24`); GUILD is in the intelligence goal set (`src/systems/strategic_systems/intelligence.py:146`). Completion: `GuildVisitPhase.resolve` (`src/engine/pipeline_phases/guild_visit.py:37-104`) has its own flag check (`:39-41`), finds an ACTIVE project of kind "guild" whose objective target is a building id within distance 1, calls `GuildAction.visit` and completes the project. The phase is registered as `run_phase("guild_visit", ..., "ENABLE_GUILD_QUEST_GENERATION")` (`src/engine/pipeline.py:373-374`): a third gate, through the FeatureFlagManager registry mode (`pipeline.py:108-116`). `GuildAction.visit` (`src/town/guild.py:28-140`) produces leads and one quest with `building_id = 1000 # Dummy guild ID` (`:119`). Access audit declares the phase's reads (`src/engine/access_audit/declarations.py:66`). An architecture guard limits `GuildAction.visit` references to that one site (`tests/architecture/test_guild_action_dormancy.py`).

**Where JOIN plugs in, independent of the flag (C1).** Every existing gate (scorer `:381`, phase `:39-41`, `run_phase` flag `pipeline.py:374`) is keyed to `ENABLE_GUILD_QUEST_GENERATION`, so JOIN cannot ride on them. The smallest shape that is unflagged (core mechanism) and leaves the quest visit untouched:
1. a separate scorer for joining (new `GoalKind` or an objective kind under GUILD), with no flag read, targeting the nearest guild hall by catalog id, scored only for a subject not already an open member of that guild;
2. a separate completion step for the JOIN objective: a new refinement phase (its own `run_phase` call with no flag argument) or a JOIN branch placed before the flag gate. A new phase must be added to `access_audit/declarations.py` and the phase inventory (`docs/performance/phase_inventory.md` is generated);
3. the join writes a typed guild update (below); it never calls `GuildAction.visit` (keeps the dormancy guard's single site).
The existing quest visit keeps its `town_hall` target (spec point 5, drafter's reading; the hall is not a quest counter in 8b).

**ClanState as the shape model.** `ClanState` (`src/core/state.py:773-822`): frozen slots dataclass, `to_canonical_dict` cached, `from_dict`. Held as `AuthoritativeState.clans: Dict[str, ClanState]` (`state.py:1397`), exposed read-only (`:1506`), digested in the checkpoint (`src/engine/checkpoint.py:303`, digest v3 comment `:27`), passed to workers (`src/engine/executor.py:332`, `src/core/worker_protocol.py:108`). Typed update: `ClanUpdate` (`src/core/update_models/world.py:197`), list `StateUpdate.clan_updates` (`src/core/updates.py:460`, noop `:486`, merge `:541`). Applied only in `ApplyPath` (`src/engine/apply.py:484-500`: creates the record if absent, set-union add/remove of member ids). Producers: `ClanLifecyclePhase` (`src/engine/pipeline_phases/clan_lifecycle.py`) and the groups phase (`src/engine/pipeline_phases/groups.py:150, :220-237`). Death detection pattern: `ClanLifecycleService.process_succession`'s `is_alive` reads this tick's `combat.alive_set is False` before state (`src/systems/social_systems/clan_lifecycle.py:104-111`). **There is no clan presenter** in `src/api/presenters/` (files: campaigns, chronicle, decisions, economy, manifest, metadata, scenarios, state); 8b needs a new shaped view (state presenter section or its own presenter + schema in `src/api/schemas.py`).

Differences 8b must take, not copy: ClanState keeps a flat `member_entity_ids` set and never ends a member's record on death; `GuildMembership` has per-record `joined_tick/left_tick/ended_by`. `ClanLifecycleService.find_clan_id_for_entity` is first-match (`clan_lifecycle.py:41`; used at `appraisal.py:63`, `contracts.py:291`, `groups.py:219`), which ruling (c) forbids copying: lookups return every membership. Adding `AuthoritativeState.guilds` touches the checkpoint digest (`checkpoint.py:303` list), field-order and digest tests (`tests/unit/core/test_pickled_record_field_order.py`, `tests/unit/engine/test_proof_digest_contract.py`, `tests/unit/perf/test_proof_digest_populated_parity.py`, `tests/unit/kernel/test_executor_context_parity.py`) and the checkpoint fill rule for older states (`src/engine/checkpoint_fields.py` FIELD_RULES).

### Q6. 8a: the occupation write path today

- `IdentityUpdate` (`src/core/updates.py:171-215`): `role_set`, `faction_set`, ... no `occupation_set`. `is_noop` (`:191-199`) and `merge` (`:201-215`) list every field by hand, so the new field must be added to both.
- Apply: `IdentityPatch.apply` (`src/engine/patches.py:205-260`) folds `role_set`/`faction_set` (`:221-222`) and rebuilds via `replace(new_id, ...)` (`:252-260`), which keeps `occupation` because it is not named. The fast path `ApplyPath._fast_replace_identity` (`src/engine/apply.py:713-736`) hand-copies every slot including `occupation` (`:735`). An `occupation_set` must be folded in `IdentityPatch.apply` and must force the non-fast branch (the fast branch is taken only when `self.identity` is None, `patches.py:250`, so it already does).
- Writers of `role_set` today (only two): `CHANGE_OCCUPATION` in `ActionIntentAdapter` (`src/engine/intent/action_intent.py:283-306`) parses the objective target `"role_<int>"` and emits `IdentityUpdate(role_set=int)`; the target is built by intelligence from the scorer's `dest_role` (`src/systems/strategic_systems/intelligence.py:1455-1464`). And coming of age in `LifecycleService` (`src/systems/lifecycle_systems/lifecycle.py:285-298`): CHILD->ADULT, `role == CITIZEN`, with a birth record, `role_set = choose_archetype(entity, state)` (`src/ai/coming_of_age.py:140-150`, candidates SHOPKEEPER/WORKER/GUARD `:27`).
- **Neither writes `occupation`.** After a job change or coming of age the label stays stale (a newborn's is None, `archetype_factory.py:234`; a compiled citizen's is "citizen"). The only runtime occupation writes are build-time (compiler `:792`, spawner `:158`, archetype factory `:167`, generator, boss/calamity, campaign rebuild).
- Destination choice: `OccupationChangeGoalScorer` (`src/ai/goals/occupation_change_scorer.py:32-104`) gates on `identity.role == CITIZEN` (`:33`), counts live bodies per `EntityRole` in the region (`:46-52`), picks the first under target with aptitude >= 5 (`:57-66`). Guards on the write path: `tests/architecture/test_role_set_identity_patch_only_guard.py`, `tests/architecture/test_faction_mutation_write_paths.py`.
- Content: `data/content/social/roles.yaml` declares `role_family` and `legacy_engine_role` for each id. `legacy_engine_role: "HERO"` is declared by `hero` (`:9`), `mage` (`:126`), `hunter` (`:180`) and `shaman` (`:189`); `role_family: "adventurer"` by `hero` (`:4`) and `hunter` (`:176`). 8a's "role_set from the occupation's declared legacy role" therefore grants HERO for four ids, not two (see Risks R4).

### Q7. 8c: the occupation-change candidate path and the four death readers

**Candidate path.** Add the adventuring occupation (`role_family == "adventurer"`) as a destination in the occupation-change decision, gated on (KNOW-05) knowing adventuring work, item 2's power judgement not "cannot overcome" for all of it, and the wits band (content). Today the scorer reads only EntityRole and aptitude; it has no read of leads, quests or the item 2 judgement. Inputs that exist: leads in `entity.strategic.leads` (LeadState, kind "location"/"danger" etc.), quests in `state.quest_registry` and the subject's projects, item 2's `can_overcome` judgement (`src/domains/combat_engagement/power.py`, done), the wits band from species content. The CITIZEN gate (`:33`) and the role counts (`:46-52`) are R3's rows (R3 point 2, last bullet: "Occupation change and coming of age ... write and read occupation, not EntityRole"). 8c must either land after R3 re-keys them or re-key only the new candidate (Risks R5).

**The four death readers** (all campaign-layer, reading `NarrativeLedgerEntry.payload["entity_role"]`):

| reader | file:line | effect |
|---|---|---|
| chronicle significance | `src/domains/chronicle/significance.py:70` (doc `:13`, `:60`, `BASE_SIGNIFICANCE` comment `:23`) | +0.3 |
| culture | `src/domains/culture/deriver.py:87-90` (doc `:12`) | adds to `hero_veneration[region]` |
| fame posthumous | `src/domains/fame/deriver.py:87` (doc `:11`) | adds death significance to fame |
| belief_institution origin | `src/domains/belief_institution/deriver.py:146` (doc `:134-137`) | prefers a "HERO" death as origin event |

**Finding: no code in `src/` writes the key `entity_role` into any payload** (grep of `"entity_role"` and `entity_role=` outside the readers: only `get_legacy_entity_role`, `entity_role_changed` event names, the metadata presenter's `entity_roles` list). The campaign orchestrator copies the world event's payload (`src/domains/campaigns/orchestrator.py:648`) for categories in `_SIGNIFICANCE_MAP` (`:63-68`, ENTITY_DEATH -> entity_death 0.5). So in a run the four branches look unreachable; only unit tests that hand-build payloads exercise them (`tests/unit/domains/chronicle/test_significance.py`, `tests/unit/domains/culture/test_culture_deriver.py`, `tests/unit/domains/fame/test_fame_deriver.py`, `tests/unit/domains/belief_institution/test_deriver.py`, `tests/integration/culture/test_culture_drift_acceptance.py`). If this holds when 8c re-checks it, removing them is run-neutral (no SimQ move), and "fame and belief read deeds and public reputation for everyone" is new behaviour, not a re-grounding.

Data that exists for "deeds and public reputation": `quest_completed` ledger entries (already the fame events, `fame/deriver.py:44`, `belief_institution/deriver.py:53`) with `subject_id`; `SocialComponent.public_reputation` (`src/core/models/social.py:52`, 0.0-2.0) and `regional_reputation` (`:48`); `EntityCarryForward.reputation` (campaign record); `ClanState.clan_reputation` (`state.py:786`). A death entry's payload has no reputation field today; the reader would need the subject's reputation at death joined from the campaign's carry-forward records or written into the death payload at the producer (a new typed field, not free-form metadata).

### Q8. Per-stage files, test domains, SimQ cells, parity and Bible rows

| stage | src / data files | test domains touched (for the @slow kit) | likely SimQ / corpus moves | parity / Bible rows |
|---|---|---|---|---|
| 8a0 | `src/core/state.py:598-599`, `src/core/builder.py:113-115`, `src/certification/scenarios.py`, `src/testing/scenario_runner.py`, `src/observability/readiness/harness.py`, `src/domains/campaigns/runner.py`, `src/domains/campaigns/state.py:154-155, :212-213`; plus test fixtures (Risk R1) | `tests/unit/core`, `tests/architecture`, `tests/unit/domains/campaigns`, `tests/certification`, `tests/mechanic_scenarios`; fixture sweep touches most unit dirs | none if live worlds are unchanged (static result: no live body relies on it); hash-equal on the gate worlds is the proof | none in the spec's 10 rows; `docs/core/entities.md:67-72` (Identity) |
| 8a | `src/core/updates.py:171-215`, `src/engine/patches.py:205-260`, `src/engine/intent/action_intent.py:283-306`, `src/systems/strategic_systems/intelligence.py:1455-1464`, `src/ai/goals/occupation_change_scorer.py`, `src/ai/coming_of_age.py`, `src/systems/lifecycle_systems/lifecycle.py:285-298` | `tests/unit/strategic`, `tests/integration/strategic`, `tests/unit/progression`, `tests/unit/domains/optimization`, `tests/integration/optimization`, `tests/architecture`, `tests/mechanic_scenarios` | small: occupation labels change on job change; any SimQ metric or reporting label keyed on `occupation_of(...)` (`observability/event_shapers.py:342`, `extraction/combat.py:83`) can move; age-tier corpus (`tests/simulation_quality/test_age_tier_transitions_corpus.py`) reads role_set | Bible 01 (Identity fields), `docs/core/entities.md`; no spec row |
| 8b | `src/core/state.py` (GuildState, GuildMembership, `guilds`), new `src/core/update_models/...` GuildUpdate + `StateUpdate.guild_updates`, `src/engine/apply.py`, `src/engine/checkpoint.py:303`, `src/engine/checkpoint_fields.py`, new guild record service, new JOIN scorer + phase (`src/ai/goals/`, `src/engine/pipeline_phases/`, `src/engine/pipeline.py`, `src/engine/access_audit/declarations.py`), presenter + schema (`src/api/`), `data/content/world/buildings.yaml` (new hall), `data/content/world_modules/hero_adventurers.yaml`, 4 `resolved/world.resolved.yaml` snapshots | `tests/unit/core`, `tests/unit/engine`, `tests/unit/ai`, `tests/unit/world`, `tests/unit/domains/faction` (pattern), `tests/api`, `tests/architecture`, `tests/integration/worldassembly`, `tests/integration/kernel` (determinism), `tests/mechanic_scenarios` | yes: grade-anchor cells of the 9 module worlds (`urban_political_*`, `crowded_frontier_*`, `frontier_marches_*`, `hero_guild_routing_*`, `simq_routing_test_*`, `unit_information_source_*`, `unit_information_density_*`, `unit_selfmodel_pilot_*`, `lifecycle_full_coverage_world_*`); `rpg_gate` worlds `urban_political`, `crowded_frontier` (not `frontier_living_world`); corpus tests that compile those worlds (`test_place_kind_settlement_classification_corpus.py`, `test_place_tied_resource_availability_corpus.py`, `test_named_refugee_threads_corpus.py`, `test_expand_territory_corpus.py`); any building-count pin | ch07 :300, :302; `organizations.md:186` (stale "left open"); new parity row for ORG-05 membership (social_narrative) |
| 8c | `src/ai/goals/occupation_change_scorer.py`, `data/content/social/roles.yaml` (leave time), the 4 derivers | `tests/unit/strategic`, `tests/integration/strategic`, `tests/unit/domains/{chronicle,culture,fame,belief_institution}`, `tests/integration/culture`, `tests/architecture` (name-switch ratchet), `tests/mechanic_scenarios` | adventuring candidate: who fights changes (quests, dens) in all three gate worlds; the 4 readers: none if Q7's finding holds | SOC-CHRON-001, WORLD-FAME-001, SOC-229 (check), ch04 :710, :725, :870, :923 |
| 8d | `src/worldbuilding/compiler.py:554`, `src/worldassembly/resolver.py:975`, `src/engine/world_dynamics.py:156-157`, `src/core/treasury.py`, `src/systems/world_systems/generator.py:151`, `data/content/world_modules/hero_adventurers.yaml`, `data/content/social/faction_relationships.yaml`, `data/content/social/perspectives.yaml`; perf literals `src/perf/governance_scenarios.py:54`, `src/perf/scenarios.py:448` | `tests/unit/resource`, `tests/unit/world`, `tests/integration/world`, `tests/unit/quest`, `tests/unit/content`, `tests/unit/content_semantics`, `tests/integration/combat` (relation integration; read only, it is a combat test file, see Risks R7), `tests/unit/observability`, `tests/mechanic_scenarios` | yes: town owner bucket and treasury key change in every world with a town; wages/upkeep top-ups now draw the TOWN_COUNCIL purse; region threat classification "settled" | TOWN-206, WORLD-107, SUB-384; `docs/mechanics/regional_sovereignty.md:14`; Bible 03 :133 |
| 8e | `src/core/enums.py:48`, `src/entities/identity_resolver.py:15, :24`, `src/content_semantics/faction.py:112-134`, `src/worldbuilding/compiler.py:57-58, :80-83`, `src/content/schema.py:297`, `data/content/social/factions.yaml`, `perspectives.yaml`, perf and certification fixtures | `tests/unit/entities`, `tests/unit/content`, `tests/unit/content_semantics`, `tests/integration/world` (`test_region_owner_sentinel.py:45-46` pins HERO_GUILD = 0), `tests/architecture`, `tests/mechanic_scenarios` | depends on what is still read; should be none | COMB-303, SUB-384; `docs/core/entities.md:113-121` (Factions table); `docs/mechanics/migration_debt.md:28` |

### Q9. Duplicates and conflicts with open tickets

Searched `agent-working/tickets/todos/` and `inprogress/` for guild, occupation, membership, treasury, hero, HERO_GUILD, role_set, IdentityComponent. No duplicate of item 8's scope. Overlaps:
- `TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES` (R3): owns the movement priority, tax/debuff, adventure routing, `filter.py:84`, `calamity.py:103`, and the occupation-change / coming-of-age EntityRole reads (R3 point 2 last bullet), which 8a and 8c edit in the same files (Risks R5).
- `TCK-20261117-TEST-FIXTURES-DECLARE-A-SPECIES-THROUGH-A-HELPER-AND-THE-BUILDER-DEFAULT-GOES`: same builder, same fixture sweep pattern (default kind "hero"). 8a0's fixture work should share its helper, not build a second one.
- `TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE`: owns `evolution.py:99` (G8). Not folded in (ruling).
- `TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE`: combat_rewards role read (HERO gold 50). Off-limits file; cited only.
- `TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END`: a per-tick coin invariant over `treasury.total_coin`; G4 can reuse it if it lands first.
- `TCK-20261028-CURRENT-PROJECT-CLEARED-WITHOUT-ENDING-LEAVES-ORPHANED-ACTIVE-RECORDS`: names `guild_visit.py:88` as an orphaning site; 8b's JOIN completion must not add a sixth.
- `TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS` (item 7, inprogress folder of staging artifacts): measurement overlap with 8c (spec §4); code-independent of 8a0 (given Q2), 8a, 8b, 8d.
- `TCK-20261020-TESTS-THAT-COMPILE-A-WORLD-WITHOUT-THE-CONTENT-CONTEXT-TRIAGE`: the context-less legacy compile path (`compiler.py:776-777`) where the "HERO"/"GUILD"/"VILLAGE" substring mapping still applies.

## Mechanics / Engine Constraints

- ID-02 amendment "adventuring is work like any other" (`docs/world_rules/foundations/identity.md:77-80`): the word names no power. Forbids any interim state where taking up adventuring grants HERO privileges (ruling 7738824590 (1)).
- ORG-05 (`docs/world_rules/institutions-politics/organizations.md:180-186`) and ORG-02: a membership is a fact about one person and one organization; join by own decision at the organization's place; leave by own decision or death; two memberships in different organizations permitted; one record at a time in the same one; a return is a new record.
- Politics-authority amendment "a town is held by its own council" (`politics-authority.md:168-170`): town_council owns towns and treasuries; the guild only its building.
- PROG-01 Q6 amendment (`capability-progression.md:61-63`): not item 8's code (TCK-20261203-LEVEL-UP...).
- Bible 03 §Treasury (`docs/mechanics/03_economic_laws.md:133-135`): one treasury per region-owner bucket, started with the sum of member factions' declared starting gold; coin never minted. G4 is this law's check for 8d.
- Bible 07 §7 (`07_social_political_dynamics.md:300, :302`): guild intelligence designed, not in effect; flag reads the run's `state.feature_flags` with OFF fallback.
- `docs/engine/authoritative_apply_contract.md` §3 and CLAUDE.md "Durable State Rule": GuildState is durable, so typed model, stable location (`AuthoritativeState.guilds`), lifecycle, presenter visibility and tests; the only writer is `ApplyPath`; the JOIN decision is read-only and emits a typed update.
- `docs/engine/kernel.md` determinism: the guild record's member order and lookups must be sorted, never set-iteration order.
- `docs/core/state.md`: immutability; the new field is exposed read-only like `clans`.

## Docs Requiring Update

Built by running `python3 tools/gate_checks/docs_search.py` over the planned changed files (16 src files) with `--old-term HERO_GUILD --old-term hero_bonus`, then judged. The search returned 107 "required", 334 "candidate", 271 "excluded" and 60 comment hits; most "required" hits are generic symbol hits (`AuthoritativeState`, `StateUpdate`) that state no fact item 8 changes. Kept after reading:

- `docs/mechanics/07_social_political_dynamics.md`: :300 and :302 say no guild building exists and ORG-05 is not implemented; 8b changes both (stage 8b).
- `docs/mechanics/04_strategic_cognition.md`: :710, :725, :870, :923 say "until item 8 stage 8c"; 8c rewrites them (stage 8c).
- `docs/mechanics/regional_sovereignty.md`: :14 says the build and liberation write HERO_GUILD until 8d (stage 8d).
- `docs/mechanics/03_economic_laws.md`: :133 treasury per bucket; 8d moves the town owner's purse to the TOWN_COUNCIL bucket and must say how hero_guild's starting gold is kept (G4) (stage 8d).
- `docs/core/entities.md`: :67-72 identity fields (8a0 default, 8a occupation write) and :113-121 Factions table (8e).
- `docs/world_rules/institutions-politics/organizations.md`: :186 "Where a person joins is open ... stage 8b" is stale per ruling 7738523355 (stage 8b).
- `docs/parity_ledger/social_narrative.yaml`: SOC-CHRON-001 (8c), SOC-229 (8c check), new ORG-05 membership row (8b).
- `docs/parity_ledger/world_dynamics.yaml`: WORLD-FAME-001 (8c), WORLD-107 (8d).
- `docs/parity_ledger/town_resource.yaml`: TOWN-206 (8d).
- `docs/parity_ledger/substrate.yaml`: SUB-384 (8d / 8e).
- `docs/parity_ledger/strategic_cognition.yaml`: STRAT-243 stale text (in whichever PR touches the row first; R3 by spec §7). Resolved by R3, not item 8, if R3 lands first: then no item 8 stage edits it.
- `docs/parity_ledger/combat_movement.yaml`: COMB-303 (8e, identity resolver table).

The `docs/mechanics/05_world_evolution.md` chapter was considered: liberation writing HERO_GUILD is documented in `regional_sovereignty.md`, and ch05 has no HERO_GUILD line (grep), so it is not required. The `docs/mechanics/migration_debt.md` line 28 names `Faction.HERO_GUILD` as compiler debt; it changes only when 8e deletes the member, and is listed under candidates for doc-updater. The `docs/plans/systemic_world/m1_kernel_spec_item_8.md` spec is a plan, not a normative doc; the BuildingType slip (Conflicts) is for rpg-planner to correct in the spec branch, not a required doc of the code stages.

### Candidate docs (triage)

The search marked these "required" (normative doc, direct hit) but on reading they do not state a fact a stage changes, or only change in a later stage's judgement; they go to doc-updater, not Verify. The 334 search "candidates" are importer/mechanism hits; the two relevant ones are listed.

| path | hit kinds | first hit line |
|---|---|---|
| docs/mechanics/migration_debt.md | path, symbol, term, mechanism | 15 (HERO_GUILD at 28; changes at 8e) |
| docs/mechanics/01_entity_anatomy.md | path, symbol, importer, mechanism | 82 (identity fields; 8a may add the occupation write) |
| docs/mechanics/05_world_evolution.md | path, symbol, importer, mechanism | 31 |
| docs/mechanics/adventure_routing_contract.md | symbol, importer, mechanism | 34 (R3's rows) |
| docs/engine/authoritative_pipeline.md | path, symbol, importer, mechanism | 11 (a new JOIN phase adds a row) |
| docs/world_rules/foundations/identity.md | path, symbol, term, importer, mechanism | 33 |
| docs/world_rules/institutions-politics/politics-authority.md | path, symbol, importer | 88 |
| docs/world_rules/capability-progression/capability-progression.md | symbol, importer, mechanism | 55 |
| docs/core/state.md | symbol, mechanism | 12 (candidate; new `guilds` field) |
| docs/performance/phase_inventory.md | symbol, importer | 24 (candidate; generated, regenerated if a phase is added) |

The other ~95 search "required" hits are generic symbol hits (`AuthoritativeState`, `StateUpdate`, `ApplyPath`, `IdentityComponent`) across `docs/engine/**` and the `docs/world_rules/**` corpus; none states a fact item 8 changes.

### Excluded docs

| path group | reason (from the search) | count |
|---|---|---|
| docs/archive/** | archive | 190 |
| docs/plans/archive/** | historical-status | 18 |
| docs/plans/systemic_world/** | historical-status | 15 |
| audit docs (docs/audits/**, compliance) | audit | 32 |
| review-record docs (incl. docs/world_rules/review-exports/*) | review-record | 11 |
| other historical-status docs | historical-status | 5 |

271 excluded in all; records, never edited.

The search's 60 comment hits were read. The ones that state a behaviour item 8 changes: `src/core/state.py:598-599` (the `# EntityRole.HERO` / `# Faction.HERO_GUILD` default comments, 8a0), `src/core/state.py:775` ("schema-only; idea 40/M4 owns lifecycle", the model 8b copies), `src/core/treasury.py:8-10` (module docstring: "today only HERO_GUILD owns regions", 8d must update it), `src/ai/goals/scorers.py:367-372` (GuildNeedScorer docstring: "no world in the real content corpus ever declares one", 8b must update it), `src/engine/intent/action_intent.py:284-289` ("Sole new producer of IdentityUpdate(role_set=...)", false already: lifecycle.py:298 also writes it; 8a rewrites it).

## Parity Ledger Overlap

All 10 rows from spec §7 re-checked at 3bb24303d; all `verified`.

| row | file | priority | test_path exists | stage |
|---|---|---|---|---|
| COMB-280 | combat_movement.yaml | **P0** | yes (`tests/unit/combat/test_combat_rewards.py`) | R3 / item 2; not item 8 |
| COMB-303 | combat_movement.yaml | P1 | yes | 8e |
| SOC-229 | social_narrative.yaml | P1 | yes (`tests/unit/social/test_party_lifecycle.py`) | check at 8c |
| SOC-260 | social_narrative.yaml | P2 | yes | R3 |
| SOC-CHRON-001 | social_narrative.yaml | P1 | yes (both paths) | 8c |
| STRAT-243 | strategic_cognition.yaml | P1 | exists but tests the wrong thing (spawn lock) | R3 (Q4) |
| SUB-384 | substrate.yaml | **P0** | first path yes (`tests/unit/worldbuilding/test_world_repository.py`); the value is a `;`-joined list of 13 paths and dirs | 8d / 8e: P0 needs its test_path passing after the change |
| TOWN-206 | town_resource.yaml | P1 | yes (`tests/unit/resource/test_tax_and_upkeep.py`) | 8d |
| WORLD-107 | world_dynamics.yaml | P1 | yes (`tests/unit/world/test_sovereignty_events.py::test_world_dynamics_flips_ownership_at_shared_threshold_boundary`) | 8d |
| WORLD-FAME-001 | world_dynamics.yaml | P2 | yes | 8c |

New row needed in 8b: ORG-05 membership (social_narrative.yaml), with a test_path to the new guild record tests.

## Prior Work

- `agent-working/stored_artifacts/TCK-20260831-CLAN-STATE-SCHEMA/`, `TCK-20260903-CLAN-LIFECYCLE-SUCCESSION/`, `TCK-20260904-CLAN-REPUTATION-ASSOCIATION/`: the ClanState schema, update and apply pattern 8b copies.
- `TCK-20260824-OCCUPATION-CHANGE-TRIGGER`: added OccupationChangeGoalScorer and CHANGE_OCCUPATION (role_set write).
- `TCK-20260902-COMING-OF-AGE-ARCHETYPE-CHOICE`: the coming-of-age role_set write.
- `TCK-20260907-SOCIALBOND-ROLE-WRITE-PATH`: the IdentityPatch-only role write guard.
- `TCK-20260807-QUEST-GUILDACTION-DEAD-WIRING`: GuildNeedScorer, GuildVisitPhase and the flag gates.
- `TCK-20260810-COGNITION-PROFILE-ADVENTURE-ELIGIBILITY`, `TCK-20260811-DELETE-ADVENTURE-DECISION-PHASE`: STRAT-243's history.
- Item 7's staging artifacts (`agent-working/staging_artifacts/TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS/`): the faction vs species hostility split 8d relies on.

## Risks and Open Questions

- **R1 (blocks 8a0's shape; needs a rpg-planner ruling).** No live world body relies on the zero default, but ~1,300 test chains do, including movement, tactical, combat and SimQ test files that are off-limits until the re-anchor. Options:
  - A. (recommended) 8a0 in two parts, like the species-helper ticket: first, a sentinel default that is refused at `build()` only for the src builders (static check over src, as K6c does for kind) plus explicit role/faction in the src sites listed in Q2 (behaviour-neutral: same values); second, after the re-anchor, the fixture sweep through the shared helper and the default's removal. G5 "static" passes for src after part one; "at t0" passes on the gate worlds (none relied on it).
  - B. Change the default now and update every fixture: touches off-limits files and flips HERO movement priority off for fixture bodies before R3a. Not recommended.
  - C. Keep the default until R3a and 8e: G5 stays unmet longer.
- **R2 (G4, needs a ruling before 8d).** Every declared faction adds the default vault gold to its bucket (`resolver.py:999-1001`, `compiler.py:352-378`). Modules declaring `hero_guild` seed `faction_hero_guild_gold`. 8d moves the towns to TOWN_COUNCIL, so the town purse that pays top-ups becomes `faction_town_council_gold`. If 8d (or 8e) drops `hero_guild` from the module's `factions:`, the world's total coin falls by that faction's starting gold and G4 ("total unchanged") fails. Decide: keep the faction declared through 8d (its vault idle), or move its starting gold into town_council at build, stated as content.
- **R3.** `RegionalSovereigntyService` is dead code (Q1): R3a's tax half is run-neutral. The 8c gate is therefore effectively "re-anchor, then the movement priority removal".
- **R4.** `legacy_engine_role: "HERO"` is declared by mage and shaman too (`roles.yaml:126, :189`), not only the adventurer family. 8a's role_set derivation must not let any occupation change reach those ids before R3a, or a mage gains HERO privileges by choice (same ID-02 objection as 8c). 8a keeps the destination set to today's three (shopkeeper, worker, guard) and adds a test.
- **R5.** 8a and 8c edit `occupation_change_scorer.py` and the coming-of-age path whose EntityRole reads (CITIZEN gate `:33`, counts `:46-52`, `lifecycle.py:291`) are R3's rows. Whichever lands second rebases; the plan should name the order. 8a can keep the role reads and only add the occupation write.
- **R6.** The four death readers appear to have no producer of `payload["entity_role"]` (Q7). 8c must confirm with a trace before claiming "run-neutral", and the "fame reads public reputation" half has no payload field to read: it needs a typed field at the producer.
- **R7.** 8d's re-key affects hostility through row existence (`legality.py:225-228` `_declares`). `tests/integration/combat/test_relation_combat_integration.py` and `tests/mechanic_scenarios/test_combat_judgement_withdrawal.py` read faction rows; the former is a combat test file (off-limits to edit until the re-anchor). 8d may run it but should not need to edit it; if it must, 8d waits.
- **R8.** `GuildVisitPhase`'s `run_phase` flag (`pipeline.py:374`) uses the FeatureFlagManager registry mode, while the scorer and phase body read `state.feature_flags`. A JOIN step that reuses this phase is gated by the registry mode; JOIN needs its own unflagged step (C1).
- **R9.** A guild hall with `maintenance_shifts > 0` adds upkeep and work demand; with 0 it is coin-neutral. The hall's catalog values decide whether 8b moves the economy pillar too.
- **R10.** 8a touches `intelligence.py:1455-1464` (target string `role_<int>` -> content id). Check it is not under any current hold before dispatch.

### Conflicts with the spec

1. Spec §3 point 5 and §4 8b name "`BuildingType.GUILD`, `src/town/buildings.py:11`". There is no `BuildingType` enum; that line is an unused `BuildingRegistry.GUILD = "GUILD"` constant, and the building kind at runtime is the lowercase catalog id. The building catalog has no guild entry, so `guild: 1` fails at resolve until 8b adds one (`data/content/world/buildings.yaml`).
2. Spec §4 8a0 says "independent if G5's static check finds no body that relies on the default". For live worlds it finds none; for test fixtures it finds ~1,300, some in off-limits files (R1).
3. Spec §4 8c and the ruling need "the R3 stage" that removes the privileges; R3 has no stages (Q1). Proposed R3a.
4. Spec §8 finding (fear/trust/resource_competition twins differ) has no decision effect (Q3).
5. Spec §3 point 1 / §4 8c cite hero and hunter as the HERO-legacy occupations; mage and shaman also are (R4).

## Anti-Drift Hazards

- Do not copy `find_clan_id_for_entity`'s first-match lookup for guilds (ruling (c)).
- Do not route JOIN through `GuildAction.visit` or the flagged phase; do not move the quest visit's `town_hall` target in 8b.
- Do not touch `legality.py`, `occupancy_snapshot.py`, `combat_rewards.py`, `adventure_scorer.py`, `domains/adventure/scoring.py`, `regional_sovereignty.py`, `filter.py:84`, `calamity.py:103`, `evolution.py:99`: R3's, R2's or other tickets'.
- Do not edit `tests/simulation_quality/**` or `grade_anchors.json` before the re-anchor; a stage's own SimQ moves are re-pinned in its own PR, attributed.
- Do not store membership on the body (the guild owns the list), and do not store it in `identity.properties` or a reason string.
- Do not add a feature flag to JOIN or the guild record (core mechanism).
- Do not let 8a grant HERO via `legacy_engine_role` for any new destination.
- 8d keeps purse amounts; it renames the owner, it never mints or drops coin.
