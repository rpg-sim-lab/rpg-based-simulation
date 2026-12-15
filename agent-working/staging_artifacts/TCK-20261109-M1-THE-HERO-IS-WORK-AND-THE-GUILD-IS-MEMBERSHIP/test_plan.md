---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP
artifact_type: test_plan
tags: [faction, economy, social, world]
---

# Test Plan — TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

Per stage of `docs/plans/systemic_world/m1_kernel_spec_item_8.md` §4 (8a0, 8a, 8b, 8c, 8d, 8e). File:line facts are in `investigation.md` (same folder), read at `3bb24303d`. Nothing was run to write this plan.

Rules that apply to every stage:
- Scoped commands only, never `pytest tests/`.
- Each behaviour PR runs the `@slow` tests of every test domain it touches, at least `tests/mechanic_scenarios` (#1093 7709730784): `pytest <domain> -m slow` per domain.
- Until the ONE SimQ re-anchor merges, no stage edits `tests/simulation_quality/**`, `tests/simulation_quality/fixtures/grade_anchors.json`, or movement, held-pursuit and combat test files. A stage may run them. A stage's own SimQ moves are re-pinned in its own PR, attributed (#715 6941107808), after the re-anchor.
- Typed durable records get a round-trip test (`to_canonical_dict` / `from_dict` and checkpoint restore); decision code gets a "reads state, mutates nothing" test; durable writes are shown to go through `ApplyPath` (the authoritative apply path) and no other writer (architecture guard).

## Regression Surface

### unit
- Identity and the write path: `tests/unit/core/test_occupation_field.py`, `tests/unit/domains/optimization/test_component_patches.py`, `tests/unit/domains/optimization/test_semantic_entity_index.py`, `tests/unit/core/test_pickled_record_field_order.py`, `tests/unit/engine/test_proof_digest_contract.py`, `tests/unit/perf/test_proof_digest_populated_parity.py`, `tests/unit/kernel/test_executor_context_parity.py`.
- Occupation change and coming of age: `tests/unit/strategic/test_occupation_change_scorer.py`, `tests/unit/strategic/test_coming_of_age_archetype_choice.py`, `tests/unit/strategic/test_intents.py`, `tests/unit/economy/test_vacancy.py`, `tests/unit/progression/test_lifecycle.py`, `tests/unit/engine/test_decisions_read_bodies_through_perception.py`, `tests/unit/observability/test_event_extractor_identity.py`.
- Guild visit: `tests/unit/ai/test_guild_need_scorer.py`, `tests/unit/engine/test_guild_visit_phase.py`, `tests/unit/world/test_guild_pipeline.py`, `tests/unit/strategic/test_opportunities.py`, `tests/unit/strategic/test_project_capacity_counts_live_projects.py`, `tests/unit/engine/test_kernel_feature_flags_propagation.py`, `tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py`.
- Clan pattern (must stay green when the guild record is added beside it): `tests/unit/domains/faction/test_clan_state.py`, `test_clan_lifecycle.py`, `test_clan_reputation_association.py`, `tests/unit/social/test_contract_lifecycle.py`.
- Death readers: `tests/unit/domains/chronicle/test_significance.py`, `test_chronicle_compiler.py`, `test_faction_chronicle.py`, `tests/unit/domains/culture/test_culture_deriver.py`, `tests/unit/domains/fame/test_fame_deriver.py`, `tests/unit/domains/belief_institution/test_deriver.py`.
- Treasury and ownership: `tests/unit/resource/test_treasury_account.py`, `test_tax_and_upkeep.py`, `test_maintenance_shift_counter.py`, `test_same_tick_wages_read_the_pending_purse.py`, `test_corpse_gold.py`, `test_rewards_repair_and_fees.py`, `test_grouped_trial_sees_its_own_earlier_intents.py`, `tests/unit/world/test_work_shift_pays_a_wage_from_the_inns_purse.py`, `tests/unit/world/test_sovereignty_events.py`, `tests/unit/quest/test_quest_transactions.py`, `test_quest_rewards.py`, `test_quest_lifecycle.py`, `tests/unit/observability/test_event_shapers_world_dynamics.py`, `test_event_extractor_world.py`.
- Content and relations: `tests/unit/content/test_faction_relationships_coverage.py`, `test_content_usage_matrix.py`, `test_layered_catalog.py`, `tests/unit/content_semantics/test_relation_species_projection.py`, `test_relation_lookup_matches_scan.py`, `test_semantics.py`, `tests/unit/entities/test_entity_identity_resolver.py`, `tests/unit/worldbuilding/test_world_repository.py`.
- STRAT-243's real coverage: `tests/unit/domains/adventure/test_eligibility_cognition_profile.py`, `tests/unit/ai/goals/test_adventure_goal_scorer.py` (run only; R3's).

### integration
- `tests/integration/strategic/test_occupation_change_reachability.py`, `tests/integration/optimization/test_component_patch_apply_parity.py`, `tests/integration/world/test_region_owner_sentinel.py`, `tests/integration/world/test_regional_sovereignty.py`, `tests/integration/culture/test_culture_drift_acceptance.py`, `tests/integration/culture/test_loyalty_drift_campaign.py`, `tests/integration/content/test_resource_region_coverage_corpus.py`, `tests/integration/worldassembly/`, `tests/integration/kernel/test_determinism_suite.py`.

### architecture
- `tests/architecture/test_role_set_identity_patch_only_guard.py`, `test_faction_mutation_write_paths.py`, `test_guild_action_dormancy.py`, `test_no_name_switches_in_decision_paths.py` (with `name_switch_allowlist.yaml`), `test_legacy_enum_usage_boundaries.py`, `test_fame_legend_fact_distinctness.py`, `test_belief_institution_write_paths.py`, `test_fidelity_write_paths.py`.

### arena-combat / movement (run, never edited before the re-anchor)
- `tests/integration/combat/test_relation_combat_integration.py`, `tests/mechanic_scenarios/test_combat_judgement_withdrawal.py`, `tests/unit/movement/`, `tests/unit/tactical/`, `tests/unit/combat/test_combat_rewards.py` (COMB-280, P0).

### mechanic scenarios
- `tests/mechanic_scenarios/test_treasury_upkeep_pays_a_town_wage.py`, `test_entity_death_authority_boundary.py`, `test_entity_role_level_up_branch_value_differential.py`, `test_natural_aging_old_age_dispatch.py`, `test_newborn_first_decision_through_the_kernel.py`, and the whole domain under `-m slow`.

## New Tests Required

### 8a0, zero defaults (G5)
| test | category | verifies | file |
|---|---|---|---|
| `test_no_src_builder_relies_on_the_identity_default` | architecture guard | AST scan of `src/`: every `V2EntityBuilder` chain and `IdentityComponent(...)` states role and faction (or copies an existing identity); the allowlist is empty | `tests/architecture/test_src_builders_state_role_and_faction.py` |
| `test_an_unstated_faction_is_refused_at_build` | unit (failure) | the default is a sentinel that `build()` refuses for a src build path; the error names the site | `tests/unit/core/test_identity_default_is_not_a_hero.py` |
| `test_a_stated_faction_builds_as_before` | unit (normal) | an explicit role/faction gives the same `to_canonical_dict` as today | same file |
| `test_carry_forward_without_role_is_refused_or_neutral` | unit (edge) | `EntityCarryForward.from_dict` with no role/faction keys does not read as HERO / HERO_GUILD | `tests/unit/domains/campaigns/test_carry_forward_identity_default.py` |
| `test_gate_worlds_t0_identity_unchanged` | integration (regression) | compiling `urban_political`, `frontier_living_world`, `crowded_frontier` at s42 gives the same role/faction per body before and after (G5 "at t0") | `tests/integration/worldassembly/test_identity_defaults_unchanged_at_t0.py` |

### 8a, occupation writer
| test | category | verifies | file |
|---|---|---|---|
| `test_identity_update_occupation_set_merge_and_noop` | unit | `occupation_set` participates in `is_noop` and `merge` (later wins) | `tests/unit/core/test_identity_update_occupation_set.py` |
| `test_identity_patch_applies_occupation_set` | unit (authoritative path) | `IdentityPatch.apply` writes `occupation`; the fast path never drops it | `tests/unit/domains/optimization/test_component_patches.py` (add case) |
| `test_change_occupation_writes_occupation_and_legacy_role` | unit (normal) | CHANGE_OCCUPATION to a content id writes `occupation_set` and `role_set` from that id's `legacy_engine_role` | `tests/unit/strategic/test_intents.py` (add case) |
| `test_change_occupation_unknown_id_fails_cleanly` | unit (failure) | an id not in `roles.yaml` writes nothing and records a failed trace | same |
| `test_coming_of_age_writes_occupation` | unit | CHILD->ADULT writes occupation and role together | `tests/unit/strategic/test_coming_of_age_archetype_choice.py` (add) |
| `test_no_occupation_change_reaches_a_hero_legacy_role` | unit (regression, ID-02) | before R3a, no destination offered by the decision or coming of age has `legacy_engine_role: HERO` (hero, hunter, mage, shaman) | `tests/unit/strategic/test_occupation_change_scorer.py` (add) |
| `test_occupation_decision_is_read_only` | architecture | scoring the occupation change leaves the state's fingerprint unchanged | `tests/unit/strategic/test_occupation_change_scorer.py` (add) |
| existing `test_role_set_identity_patch_only_guard.py` extended | architecture | `occupation_set` too is produced only as a typed update and applied only by IdentityPatch | `tests/architecture/test_role_set_identity_patch_only_guard.py` |
| `test_checkpoint_round_trip_keeps_occupation_after_change` | unit (round trip) | a changed occupation survives checkpoint save/restore | `tests/unit/core/test_occupation_field.py` (add) |

### 8b, guild record and guild hall (G3, G7)
| test | category | verifies | file |
|---|---|---|---|
| `test_guild_state_round_trip` | unit (round trip) | `GuildState` and `GuildMembership` `to_canonical_dict`/`from_dict`, canonical order sorted; checkpoint restore of `AuthoritativeState.guilds`; an older checkpoint without the field is filled by its FIELD_RULE | `tests/unit/core/test_guild_state.py` |
| `test_join_at_the_guild_hall_opens_one_membership` | unit (normal) | a completed JOIN visit at the hall emits a typed guild update; after apply the record has the member with `joined_tick` = the tick | `tests/unit/engine/test_guild_join_phase.py` |
| `test_join_needs_the_hall_not_the_town_hall` | unit (edge) | arriving at a `town_hall` with a JOIN objective opens nothing | same |
| `test_join_works_with_the_quest_flag_off` | unit (C1) | `ENABLE_GUILD_QUEST_GENERATION` OFF in `state.feature_flags` and in the registry: JOIN still completes; the quest visit still does nothing | same |
| `test_second_join_while_open_is_refused` | unit (failure, G3) | a person with an open record in a guild cannot open a second in the same guild | same |
| `test_leave_closes_with_left` | unit | the leave decision sets `left_tick` and `ended_by=LEFT`; a later join is a new record | `tests/unit/domains/guild/test_guild_membership_lifecycle.py` |
| `test_death_closes_in_the_death_tick` | unit (G3) | a member whose `combat.alive_set` is False this tick has its record closed with `ended_by=DEATH`, `left_tick` = that tick | same |
| `test_two_guild_memberships_lookup_returns_both` | unit (**binding, ruling (c)**) | a person who is a member of guild A and guild B: the lookup returns both memberships, sorted by guild id; never the first match | same |
| `test_no_first_match_guild_lookup` | architecture | no guild lookup returns a single id for a person (no `find_*_id_for_entity` shape in the guild module) | `tests/architecture/test_guild_membership_write_paths.py` |
| `test_guild_record_written_only_by_apply` | architecture (authoritative path) | `AuthoritativeState.guilds` is assigned only in `ApplyPath`; the JOIN scorer and phase emit updates only | same |
| `test_join_decision_is_read_only` | architecture | scoring JOIN leaves the fingerprint unchanged | same |
| `test_membership_gives_nothing` | unit (Q3 A) | a member and a non-member get the same service, price and quest at the counter | `tests/unit/domains/guild/test_guild_membership_lifecycle.py` |
| `test_guild_view_is_shaped` | api | the presenter returns the schema (ids, ticks, ended_by as strings), never the dataclass | `tests/api/test_guild_presenter.py` |
| `test_module_worlds_have_exactly_one_guild_hall` | integration (G7) | every world with `hero_adventurers` compiles to exactly one guild with exactly one building of the hall's kind; `frontier_living_world` and other worlds have none | `tests/integration/worldassembly/test_guild_hall_per_module_world.py` |
| `test_guild_hall_catalog_entry_resolves` | unit | the hall's catalog id resolves; `BuildingState.kind` equals it | `tests/unit/content/test_guild_hall_building.py` |
| `test_join_phase_declared_in_access_audit` | unit | a new phase is listed in `access_audit/declarations.py` | covered by the existing access-audit test if the phase is added there |

### 8c, taking up and leaving adventuring, and the death readers (G1, G6; plan now, merge after R3a)
| test | category | verifies | file |
|---|---|---|---|
| `test_adventuring_is_a_candidate_when_work_is_known` | unit (normal) | a subject that knows a posted quest or den lead, is not "cannot overcome" for all of it, and has the wits band, gets an adventurer-family destination | `tests/unit/strategic/test_occupation_change_adventuring.py` |
| `test_no_known_work_no_candidate` | unit (edge) | no lead/quest known: no adventuring candidate (no timer, level or birth roll) | same |
| `test_cannot_overcome_all_no_candidate` | unit (edge) | item 2's judgement "cannot overcome" for every known job: none | same |
| `test_low_wits_no_candidate` | unit (edge) | below the wits band: none | same |
| `test_adventurer_is_read_by_role_family_not_id` | unit (regression) | a content-only adventurer id (test catalog) is offered; the id "hero" is never compared | same |
| `test_leaving_after_the_declared_time` | unit | knowing no such work for the declared time (roles.yaml) makes leaving win | same |
| `test_adventuring_set_only_by_own_decision` | architecture (G1) | the only writers of an adventurer-family occupation after t0 are CHANGE_OCCUPATION (own decision) | `tests/architecture/test_role_set_identity_patch_only_guard.py` (extend) |
| `test_taking_up_adventuring_grants_no_movement_priority` | integration (ID-02) | after R3a, an adventurer and a worker of equal hp ratio get the same movement priority (runs, not edits, the movement code) | `tests/integration/strategic/test_adventuring_grants_no_privilege.py` |
| `test_death_significance_ignores_the_label` | unit | a death entry with `entity_role: "HERO"` and one without score the same | `tests/unit/domains/chronicle/test_significance.py` (update) |
| `test_culture_veneration_not_by_label` | unit | same for culture | `tests/unit/domains/culture/test_culture_deriver.py` (update) |
| `test_posthumous_fame_from_deeds_and_reputation` | unit | a death adds fame from the subject's deeds and public reputation, for any subject; a label alone adds nothing | `tests/unit/domains/fame/test_fame_deriver.py` (update) |
| `test_belief_origin_not_by_label` | unit | the origin-event choice reads the same inputs as fame | `tests/unit/domains/belief_institution/test_deriver.py` (update) |
| `test_no_entity_role_read_in_narrative_derivers` | architecture | the four derivers no longer read `entity_role` (name-switch ratchet rows drop) | `tests/architecture/test_no_name_switches_in_decision_paths.py` |

### 8d, towns' owner and treasury (G4)
| test | category | verifies | file |
|---|---|---|---|
| `test_town_region_owned_by_its_declared_faction` | unit | build (compiler and resolver) gives a town region its declared faction, default `town_council`, never HERO_GUILD | `tests/unit/worldbuilding/test_town_owner_is_declared.py` |
| `test_liberation_writes_the_town_owner` | unit | a liberation flip writes the declared town faction; the event payload names it | `tests/unit/world/test_sovereignty_events.py` (update) |
| `test_treasury_key_follows_the_owner` | unit | the town's wages and top-ups draw `treasury_key(TOWN_COUNCIL)` | `tests/unit/resource/test_treasury_account.py` (add) |
| `test_coin_total_unchanged_at_t0` | integration (G4) | for the 3 gate worlds at s42, `total_coin` at t0 equals BASE's | `tests/integration/world/test_town_owner_rekey_conserves_coin.py` |
| `test_coin_total_unchanged_every_tick` | integration (G4) | over the hunger W window (24,000 ticks, or the per-tick invariant from TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK if it has landed) the difference against BASE's total is 0 at every tick | same file, `@pytest.mark.slow` |
| `test_trio_faction_is_the_council` | unit | the hero_adventurers bodies build with the town's faction; occupation stays `hero` | `tests/integration/worldassembly/test_hero_adventurers_faction.py` |
| `test_rekeyed_rows_keep_hostility_and_declaration` | unit (regression) | for every pair the dropped/re-keyed rows touched (goblin_warband, merchant_league, forest_wardens vs the trio), `project_relation` labels and `LegalityServiceV2._declares` results equal BASE's | `tests/unit/content_semantics/test_town_council_rekey_relations.py` |
| `test_wardens_alliance_kept` | unit | forest_wardens <-> town_council is ally after the re-key | same |
| `test_no_reader_of_fear_trust_resource_competition` | architecture | no src module reads those three axes from a faction relationship (pins investigation Q3, so a future reader is noticed) | `tests/architecture/test_faction_axis_readers.py` |

### 8e, deletions
| test | category | verifies | file |
|---|---|---|---|
| `test_hero_guild_member_gone` | architecture | `Faction.HERO_GUILD`, the `hero_guild` faction and `hero_guild_perspective` are absent; no `src/` reference | `tests/architecture/test_no_name_switches_in_decision_paths.py` (ratchet) |
| `test_region_owner_sentinel` update | integration | the sentinel test no longer pins HERO_GUILD = 0 | `tests/integration/world/test_region_owner_sentinel.py` |
| `test_identity_resolver_table` update | unit | COMB-303's table without HERO_GUILD | `tests/unit/entities/test_entity_identity_resolver.py` |

## Proof Plan

### AC1: No decision reads a HERO role or the hero-guild faction as a kind
- **level**: architecture guard + integration.
- **proof kind**: ratchet (static) and invariant.
- **oracle source**: ID-02 amendment (`docs/world_rules/foundations/identity.md:77-80`), spec §3 points 4-9; parity rows SOC-CHRON-001, WORLD-FAME-001, TOWN-206, WORLD-107, SUB-384, COMB-303.
- **expected effect**: item 8's own rows of `name_switch_allowlist.yaml` drop to 0 stage by stage (G2 reaches 0 only after R3 and 8e).
- **selected commands**: `pytest tests/architecture/test_no_name_switches_in_decision_paths.py tests/architecture/test_legacy_enum_usage_boundaries.py -q`.
- **negative cases**: a body labelled "HERO" in a payload gets no bonus; a town region never gets HERO_GUILD.

### AC2: Membership is durable typed state with a lifecycle and tests
- **level**: unit + architecture + integration.
- **proof kind**: round trip, lifecycle invariant (G3), authoritative-path guard.
- **oracle source**: ORG-05 (`organizations.md:180-186`), ORG-02, ruling #634 7738824590 (c); new parity row (ORG-05, social_narrative.yaml).
- **expected effect**: join, leave and death produce records with the right ticks and `ended_by`; two guilds return two memberships; only ApplyPath writes.
- **selected commands**: `pytest tests/unit/core/test_guild_state.py tests/unit/domains/guild tests/unit/engine/test_guild_join_phase.py tests/architecture/test_guild_membership_write_paths.py tests/api/test_guild_presenter.py -q`.
- **negative cases**: second open record in one guild refused; join at the town hall opens nothing; a dead member's record never stays open past its death tick.
- **fixtures**: the clan tests' state builders (`tests/unit/domains/faction/test_clan_state.py`) as the pattern.

### AC3: Tests, parity ledger and Bible in the same change
- **level**: unit (docs-coverage) per stage.
- **proof kind**: regression.
- **oracle source**: CLAUDE.md "Authoritative Mechanics Rule"; spec §7.
- **expected effect**: each stage PR lists its parity rows with before/after and edits the Bible lines in `investigation.md` "Docs Requiring Update".
- **selected commands**: `python3 tools/gate_checks/done_checker_static.py --ticket-id TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP`.

### AC (spec G-counts): see "Own-job counts" below.

## Own-job counts G1-G8: how each is measured

3 gate worlds (`urban_political`, `frontier_living_world`, `crowded_frontier`) x s42, spied plus twin (spec §5). HARD unless REPORTED. Each count is computed from typed records (state, events, the run ledger), not log text.

| count | stage | measured by | pass |
|---|---|---|---|
| G1 adventuring occupations not set by the subject's own decision (or the declared start) | 8c | static: the extended write-path guard (only CHANGE_OCCUPATION writes `occupation_set`); run: diff each body's `occupation` across ticks in the spied run, join each change to a CHANGE_OCCUPATION intent trace of the same body and tick; t0 occupations of the hero_adventurers trio and campaign actors are the declared start | 0 |
| G2 readers of `EntityRole.HERO` / `Faction.HERO_GUILD` in decision paths | every stage (own rows) | `tests/architecture/test_no_name_switches_in_decision_paths.py` allowlist row count for HERO / HERO_GUILD, before/after per stage | each stage's own rows 0; total 0 only after R3 and 8e |
| G3 memberships with no join decision, or open after the member's death tick; two open records of one person in one guild | 8b | run: walk `state.guilds` at every tick of the spied run; each record's `joined_tick` must match a JOIN completion event for that body and tick; each dead body's records must be closed at its death tick; count (person, guild) pairs with more than one open record | 0 |
| G4 coin total unchanged by 8d | 8d | `src/core/treasury.py::total_coin` at t0 and at every tick of the 24,000-tick hunger W window, arm 8d minus BASE (or the per-tick Hard Law from TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK) | difference 0 at t0 and every tick |
| G5 a body built without a stated faction or occupation reads as a hero of the guild | 8a0 | static: the new src builder guard (AST scan); t0: count bodies with role 0 or faction 0 whose build site stated neither, on the 3 compiled gate worlds | 0 |
| G6 at least one take-up and one leave of adventuring in the three worlds at W | 8c | count CHANGE_OCCUPATION traces to and from an adventurer-family id across the three worlds at W | >= 1 each, else REPORTED "not exercised" (never a pass) |
| G7 every gate world with hero_adventurers has exactly one guild with a building; others none | 8b | t0: count `state.guilds` entries and their `building_ids` per gate world (`urban_political` and `crowded_frontier` have the module; `frontier_living_world` does not) | 1 / 1 / 0 |
| G8 a body below the wits band holding unspent points after a level-up | TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE | measured where that ticket lands (spec §3 point 10) | 0 |

REPORTED rows (not pass/fail): adventurers per world per day; quests accepted per occupation; wages and tax per treasury before/after (8d); guild visits by members and non-members (8b); deaths by cause.

## Scoped Pytest Commands

Per stage, regression first, then the `@slow` kit of every touched domain.

- 8a0: `pytest tests/unit/core tests/architecture tests/unit/domains/campaigns tests/certification -q`; `pytest tests/integration/worldassembly -q`; slow: `pytest tests/mechanic_scenarios tests/unit/core tests/integration/worldassembly -m slow -q`. If the fixture sweep (part two) is in the PR: the slow kit of every swept test domain.
- 8a: `pytest tests/unit/strategic tests/integration/strategic tests/unit/progression tests/unit/domains/optimization tests/integration/optimization tests/unit/core/test_occupation_field.py tests/architecture/test_role_set_identity_patch_only_guard.py tests/architecture/test_faction_mutation_write_paths.py -q`; slow: `pytest tests/mechanic_scenarios tests/unit/strategic tests/integration/strategic tests/unit/progression -m slow -q`.
- 8b: `pytest tests/unit/core tests/unit/engine tests/unit/ai tests/unit/world tests/unit/domains/faction tests/unit/domains/guild tests/api tests/architecture tests/integration/worldassembly tests/integration/kernel/test_determinism_suite.py tests/unit/content -q`; slow: `pytest tests/mechanic_scenarios tests/unit/engine tests/unit/world tests/integration/worldassembly tests/integration/kernel -m slow -q`; after the re-anchor, the SimQ corpus of the module worlds (re-pin in its own PR).
- 8c: `pytest tests/unit/strategic tests/integration/strategic tests/unit/domains/chronicle tests/unit/domains/culture tests/unit/domains/fame tests/unit/domains/belief_institution tests/integration/culture tests/architecture -q`; slow: `pytest tests/mechanic_scenarios tests/unit/strategic tests/integration/strategic tests/integration/culture -m slow -q`.
- 8d: `pytest tests/unit/resource tests/unit/world tests/integration/world tests/unit/quest tests/unit/content tests/unit/content_semantics tests/unit/observability tests/unit/worldbuilding tests/architecture -q`; run (not edit) `pytest tests/integration/combat/test_relation_combat_integration.py tests/mechanic_scenarios/test_combat_judgement_withdrawal.py -q`; slow: `pytest tests/mechanic_scenarios tests/unit/resource tests/unit/world tests/integration/world -m slow -q`.
- 8e: `pytest tests/unit/entities tests/unit/content tests/unit/content_semantics tests/integration/world tests/architecture tests/unit/worldbuilding -q`; slow: `pytest tests/mechanic_scenarios tests/integration/world -m slow -q`.

## Anti-Drift Test Guards

- `tests/architecture/test_guild_action_dormancy.py` stays green: JOIN must not add a `GuildAction.visit` reference.
- `tests/unit/ai/test_guild_need_scorer.py` and `tests/unit/engine/test_guild_visit_phase.py` stay green unchanged: the quest visit keeps its `town_hall` target and its flag (8b).
- `tests/unit/combat/test_combat_rewards.py` (COMB-280, P0) unchanged: HERO_KILL is not item 8's.
- `tests/unit/domains/adventure/test_eligibility_cognition_profile.py` unchanged: adventure routing is R3's.
- The new `test_no_occupation_change_reaches_a_hero_legacy_role` (8a) and `test_taking_up_adventuring_grants_no_movement_priority` (8c) catch any interim state where a chosen job grants a label privilege.
- The new `test_no_reader_of_fear_trust_resource_competition` catches a future reader that would make 8d's twin mismatch matter.
- `tests/integration/kernel/test_determinism_suite.py` and the proof-digest tests catch a non-sorted guild record entering the digest.
