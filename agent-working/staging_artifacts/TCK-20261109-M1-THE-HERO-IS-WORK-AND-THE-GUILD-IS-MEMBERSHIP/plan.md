---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP
artifact_type: plan
tags: [faction, economy, social, world]
---

# Implementation Plan — TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

## Summary

Item 8 ships as seven units: 8a0, JOIN/C1, 8a, 8b, 8c, 8d and 8e. Each unit has its own merge gate. The kernel spec (`docs/plans/systemic_world/m1_kernel_spec_item_8.md`, §3 points 1-10, §4) is the design. `investigation.md` holds the file facts. `test_plan.md` holds the tests. This plan only orders the work, names files and gates, and records how the rulings shaped each stage. It does not restate the spec.

Rulings applied (all on #634):
- 7738523355: ownership split, C1, no town_hall fallback.
- 7738824590: 8c after R3's privilege removal, 8b after the ONE re-anchor, 8e after R2/R3/item 7, (c) ruled A.
- 7739331577: the latest. It covers A (R3a), B (the 8a0 split), C (the 8d seed), D (8a destinations), E (the death readers) and the unflagged JOIN.

R3a is now `TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF`, drafted in this worktree and still uncommitted. It owns the movement priority, the dead tax and debuff in `regional_sovereignty.py`, the `legacy_engine_role: HERO` of hero, mage, hunter and shaman, and STRAT-243's cite fix. This plan references R3a as a dependency only (ruling A).

### Cite check at branch HEAD `9086f41a3` (origin/main moved 1 commit past `150f27a67` with no `src/` or `data/content` change)

The investigation's cites were spot-checked, and these still hold: `state.py:598-599`, `builder.py:115`, `campaigns/state.py:154-155, :212-213`, `updates.py:171`, `patches.py:221-222, :250`, `action_intent.py:283`, `intelligence.py:1455-1464`, `occupation_change_scorer.py:33`, `coming_of_age.py:27`, `lifecycle.py:291-298`, `roles.yaml:4, :9, :126, :176, :180, :189`, `compiler.py:56-57, :80-83, :354-378, :554`, `resolver.py:975, :999-1001`, `world_dynamics.py:156-157`, `generator.py:151`, `treasury.py:23-25`, `scorers.py:381-390`, `pipeline.py:374`, `guild.py:119`, `state.py:1397`, `apply.py:484`, `checkpoint.py:303`, `updates.py:460`, the four death readers (`significance.py:70`, `culture/deriver.py:89`, `fame/deriver.py:87`, `belief_institution/deriver.py:146`) and ch07 `:300, :302`.

What moved or was wrong:
- **Item 2's "cannot overcome" judgement** is `can_overcome` at `src/engine/appraisal.py:103`, not `domains/combat_engagement/power.py` (investigation Q7). `power.py` holds `true_power` and `apparent_power` only.
- **`organizations.md:186` is already rewritten on this branch.** The diff `origin/main...HEAD` shows the "settled within Q4" text. Spec §2 still calls it stale, so spec §2 is the stale line. 8b changes only ORG-05's evidence status.
- **ch05 `05_world_evolution.md:736`** documents posthumous fame as `payload["entity_role"] == "HERO"`. The investigation's docs list left it out. It is added to 8c below.
- **The HERO_GUILD bucket is shared.** `factions.yaml` gives `legacy_engine_bucket: HERO_GUILD` to `hero_guild` (`:9`), `forest_wardens` (`:83`) and `dwarven_mine_clan` (`:105`). A scan of all world files shows `dwarven_mine_clan` or `forest_wardens` in 8 worlds, including gate world `frontier_living_world`. In those worlds the `faction_hero_guild_gold` treasury holds their seeds too. This bears on ruling C and on 8e (Q4).
- **Each faction's starting gold is the same content default.** `resolver.py:1000` reads `get_faction_vault_defaults()["starting_gold"]`, from `content_semantics/defaults.py:64-67`. No faction declares its own amount, so no content field can "move a seed" by itself (Q3).
- **Every world that declares a HERO_GUILD-bucket faction also declares `town_council`.** This comes from the same scan: 15 worlds, 0 without a council.

## Stages

### 8a0 — defaults stated on every src path (spec point 8; ruling B, 7739331577)

**Gate:** independent of item 7 and R3/R3a. The investigation's Q2 AST scan found no live world body that relies on the 0 default. Hash-equal, so it merges as soon as #1139 merges, without waiting for the re-anchor (7740252357).

**Steps**
1. **Static guard.** Add `tests/static/test_src_builders_state_role_and_faction.py` (tests/static, not tests/architecture: that tree is testing-planner's; rpg-planner-ubuntu 2026-12-15). It AST-scans `src/` for every `V2EntityBuilder(...)` chain and every direct `IdentityComponent(...)` call. Each must state `role` and `faction` or copy an existing identity. The allowlist starts empty and stays empty. This is the "checked at build" of ruling B for src paths. A runtime refusal inside `build()` would break the 1,274 test chains that the later sweep fixes, so it is not done now.
2. **State the values that are used today**, with no change in value:
   - `src/certification/scenarios.py`: role at :21, :106, :118, :147, :158, :186, :197, :208, :239, :251, :262 and :292; role and faction at :416, :437 and :478.
   - `src/testing/scenario_runner.py:56-61`.
   - `src/observability/readiness/harness.py:100`.
   - `src/domains/campaigns/runner.py:49-66`: actors get `role=EntityRole.HERO, faction=Faction.HERO_GUILD`, stated. Their occupation stays "hero" (Q2 A).
   - The goblin bodies in the certification fixtures stay HERO-role. That is today's value, and it is listed for R3.
3. **`EntityCarryForward.from_dict`** (`src/domains/campaigns/state.py:212-213`) reads the `role` and `faction` keys. A missing key raises a typed error that names the record and the key. `to_dict` already writes both keys (`:38-39`), so only a hand-made legacy dict can hit the error. The dataclass defaults at `:154-155` stay until the sweep.
4. **Change the comments only** at `state.py:598-599` to say "stated on every src path; the default goes with TCK-20261117-...". The default values do not change (ruling B).

**Do NOT touch:**
- The `IdentityComponent` or `V2EntityBuilder` default values.
- Any `tests/` fixture chain. The sweep and the removal of the 0 default happen after the re-anchor under `TCK-20261117-TEST-FIXTURES-DECLARE-A-SPECIES-THROUGH-A-HELPER-AND-THE-BUILDER-DEFAULT-GOES`.
- The `compiler.py:56-57, :80-83` substring mapping. It is R2/8e's.

**Run-neutral:** yes, shown by three checks:
- `test_gate_worlds_t0_identity_unchanged`: the 3 gate worlds at s42 give the same role and faction per body.
- The certification scenario outputs are byte-equal before and after.
- A no-src-diff argument: every changed line states the value the default supplied. Here hash-equality is the right proof, because no decision input changes.

**Tests (test_plan 8a0):**
- `test_no_src_builder_relies_on_the_identity_default`
- `test_carry_forward_without_role_is_refused_or_neutral`, written as the refusal case
- `test_gate_worlds_t0_identity_unchanged`
- `test_a_stated_faction_builds_as_before`
- Drop `test_an_unstated_faction_is_refused_at_build` from this PR. It belongs to the sweep ticket, because it needs the default gone.

**Docs:** `docs/core/entities.md:67-72` gets one line: "stated on every src path; the default goes with TCK-20261117-…". No parity row.

**Done:** defaults are stated on every src path. The static guard is green with an empty allowlist. `from_dict` refuses missing keys. The default is not removed.

### JOIN/C1 — joining and leaving as their own unflagged step (C1; 7738523355, 7739331577)

**Gate:** needs 8b's record, so it ships in the 8b PR as separate commits after 8b steps 1-4, and merges after the ONE re-anchor. The record without its join writer would be durable state with no lifecycle, so the two are not split across PRs.

**Placeholder:** steps 1 and 3 wait on **Q1** (what makes a person want to join) and step 4 waits on **Q2's leave half**. Do not implement them until u24 rules.

**Steps**
1. **[PLACEHOLDER Q1] Join scorer.** Add a `GuildJoinScorer` (new `GoalKind` or objective kind; implementer's choice, registered beside `GoalKind.GUILD` in `src/ai/goals/__init__.py:24`). It reads no feature flag. It targets the nearest guild hall by its catalog id through `SpatialQueryService.nearest_building` (`src/engine/spatial_query.py:32-44`), never `town_hall`. It scores 0 when the subject already holds an open record in that guild. It is read-only.
2. **Join completion.** Add a refinement phase, `guild_join`, under `src/engine/pipeline_phases/`.
   - It is registered in `src/engine/pipeline.py` with its own `run_phase` call and **no flag argument**, unlike `pipeline.py:374`.
   - When a subject with an ACTIVE JOIN objective is within distance 1 of the hall, it emits a typed `GuildUpdate(join=...)` and completes the project.
   - It never calls `GuildAction.visit`, which keeps the single site that `test_guild_action_dormancy.py` pins.
   - Declare its reads in `src/engine/access_audit/declarations.py` and regenerate `docs/performance/phase_inventory.md`.
   - Do not add a sixth orphaned-project site. See `TCK-20261028-CURRENT-PROJECT-CLEARED-WITHOUT-ENDING-LEAVES-ORPHANED-ACTIVE-RECORDS`: complete the project the way `guild_visit.py` does, and do not clear it.
3. **[PLACEHOLDER Q1] Leave decision.** The subject's own decision emits `GuildUpdate(leave=...)`, with `ended_by=LEFT` and `left_tick` set to the tick. Leaving needs no permission (ORG-05).
4. **Death closure.** In the death tick, every open record of a body whose `combat.alive_set is False` this tick closes with `ended_by=DEATH`. This follows the clan's `is_alive` pattern (`src/systems/social_systems/clan_lifecycle.py:104-111`), except that the record is closed rather than dropped.

**Other writers to `AuthoritativeState.guilds`:** these three steps are the only producers, and `ApplyPath` is the only writer. Same-tick ordering inside the apply:
- joins first, then leaves, then the death closure;
- a JOIN by a body that dies this tick is refused;
- a JOIN while a record in the same guild is open is refused (G3).

The order is fixed by sorted entity id, so it stays deterministic.

**Do NOT touch:**
- `GuildNeedScorer`, its `town_hall` target or its flag (`scorers.py:379-395`).
- `GuildVisitPhase` (`guild_visit.py`) and the flagged `run_phase` at `pipeline.py:374`.
- `GuildAction.visit`.

The quest visit stays as it is (C1). The investigation proposed this and nobody ruled otherwise.

**Run-neutral:** no, because JOINs happen. The cost is measured with 8b.

**Tests (test_plan 8b):**
- `test_join_at_the_guild_hall_opens_one_membership`
- `test_join_needs_the_hall_not_the_town_hall`
- `test_join_works_with_the_quest_flag_off`
- `test_second_join_while_open_is_refused`
- `test_leave_closes_with_left`
- `test_death_closes_in_the_death_tick`
- `test_join_decision_is_read_only`
- `test_join_phase_declared_in_access_audit`
- `tests/unit/engine/test_guild_visit_phase.py` and `tests/unit/ai/test_guild_need_scorer.py` stay green and unedited.

**Docs:** `docs/engine/authoritative_pipeline.md` gets a row for the phase, and `phase_inventory.md` is regenerated. The parity row goes in with 8b.

**Done:** joins and leaves happen with the quest flag OFF, through typed updates applied only by `ApplyPath`.

### 8a — occupation writer (spec point 1; ruling D, 7739331577)

**Gate:** independent of item 7 and R3/R3a, because `role_set` keeps its values. If the SimQ corpus moves, merge after the re-anchor, with this PR's own attributed re-pin (#715 6941107808).

**Steps**
1. **`IdentityUpdate.occupation_set: Optional[str] = None`**, appended last (`src/core/updates.py:171`).
   - Add it to `is_noop` and to `merge`. `merge` uses later-wins, the same rule as `role_set`.
   - Other writers to the identity update: coming of age (`lifecycle.py:298`) and CHANGE_OCCUPATION (`action_intent.py:283`). Each sets `role_set` and `occupation_set` together, so a merge keeps the pair from one producer. Add a test that two producers in one tick never leave a mixed pair.
2. **`IdentityPatch.apply`** (`src/engine/patches.py:221-222`) folds `occupation_set` into the rebuilt identity. The fast path at `:250` is taken only when there is no identity update, so it is unaffected (`apply.py:713-736` copies `occupation` unchanged).
3. **Candidate list in content.** The three career destinations are declared as `roles.yaml` ids: `shopkeeper`, `worker` and `guard`, in today's `_CANDIDATE_ROLES` order (`coming_of_age.py:27`; the scorer has the same order). They are declared by a new field on those three entries. The legacy role of each comes from `RoleSemanticsService.get_legacy_entity_role(id)` (`src/content_semantics/role.py:18`).
   - The scorer keeps its EntityRole counts and the CITIZEN gate (R3's rows, investigation R5) and keys them by each id's legacy role. Keeping the same order and the same int values keeps the `weighted_choice` list (`coming_of_age.py:146-148`) identical.
   - A content validator refuses a candidate whose `legacy_engine_role` is HERO **until R3a lands** (ruling D). That excludes hero, mage, hunter and shaman.
4. **CHANGE_OCCUPATION** (`action_intent.py:283-306`) reads the content id from the objective target. `intelligence.py:1464` builds that target from the scorer's metadata, and `role_<int>` becomes an occupation id. CHANGE_OCCUPATION emits `occupation_set=<id>` and `role_set=<legacy role of id>`. An unknown id writes nothing and records a failed trace. Rewrite the stale comment at `:284-289`: it says "sole producer", but `lifecycle.py:298` also writes `role_set`.
5. **Coming of age** (`lifecycle.py:291-298`, `coming_of_age.py:140-150`) maps the drawn role to its candidate id and writes both fields.

**Do NOT touch:**
- The scorer's CITIZEN gate (`occupation_change_scorer.py:33`) and its role counts (`:46-52`). They are R3's.
- `calamity.py:103` and `party_composition.py:53`. They are R3's.
- `roles.yaml` `legacy_engine_role` values. They are R3a's.

**Run-neutral:** decisions yes, observability no.
- The `role_set` sequence is identical. The decision readers of `occupation` (`environment.py:86` "stronghold", `calamity.py:103` "hero", `creature_territory.py:59` creature labels, `party_composition.py:53` hero/ranger/hunter/scout) match none of shopkeeper, worker or guard.
- Show it with a paired run on the 3 gate worlds at s42 whose state fingerprint, with `occupation` masked, is equal at every tick.
- Not hash-equal: a grown-up child's occupation changes from None to an id. `SPAWN_CADENCE_EXCLUDED_OCCUPATIONS` contains None (`observability/entity_kind_constants.py:9`; it is read in `extraction/resources.py:88`), so SimQ extraction can move. Report the movement and re-pin it after the re-anchor.

**Tests (test_plan 8a):**
- `test_identity_update_occupation_set_merge_and_noop`
- `test_identity_patch_applies_occupation_set`
- `test_change_occupation_writes_occupation_and_legacy_role`
- `test_change_occupation_unknown_id_fails_cleanly`
- `test_coming_of_age_writes_occupation`
- `test_no_occupation_change_reaches_a_hero_legacy_role`
- `test_occupation_decision_is_read_only`
- the extended `test_role_set_identity_patch_only_guard.py`
- `test_checkpoint_round_trip_keeps_occupation_after_change`
- the mixed-pair merge test from step 1

**Docs:** `docs/core/entities.md:67-72` (occupation is now written at job change and coming of age) and ch01's identity fields if they state otherwise. No parity row.

**Done:** every job change and every coming of age writes a content-id occupation. No HERO-legacy id is reachable before R3a.

### 8b — guild record and guild hall content (spec point 5; G3, G7)

**Gate:** the code may proceed now, but it merges after the ONE SimQ re-anchor (7738824590). Independent of item 7 and R3. JOIN/C1 rides in the same PR.

**Steps**
1. **`GuildMembership` and `GuildState`.** Frozen slots dataclasses in `src/core/state.py`, shaped like `ClanState` (`state.py:773-822`) but with per-record `joined_tick`, `left_tick` and `ended_by` ∈ {LEFT, DEATH, DISSOLVED}.
   - Members and records are sorted in `to_canonical_dict`.
   - Add `AuthoritativeState.guilds: Dict[str, GuildState]`, exposed read-only like `clans` (`state.py:1397, :1506`).
2. **Durability plumbing.** This is the same list of sites the clan used:
   - the `GuildUpdate` typed model (`src/core/update_models/world.py`, beside `ClanUpdate` `:197`);
   - `StateUpdate.guild_updates`, plus noop and merge (`updates.py:460, :486, :541` pattern);
   - `ApplyPath` application (`apply.py:484-500` pattern), the only writer;
   - the checkpoint digest list (`checkpoint.py:303`) and a FIELD_RULE in `checkpoint_fields.py` that fills older checkpoints with `{}`;
   - the worker protocol and executor (`executor.py:332`, `worker_protocol.py:108`).
3. **Lookups return all of a person's memberships, sorted by guild id** (ruling (c), 7738824590). Nothing like `find_clan_id_for_entity` (`clan_lifecycle.py:41`) is added.
4. **Guild hall content.**
   - A new building catalog entry in `data/content/world/buildings.yaml` (id e.g. `guild_hall`). The catalog has no guild entry today. There is no `BuildingType` enum: `src/town/buildings.py:11` is an unused string constant (investigation, "Conflicts" item 1).
   - `buildings: {guild_hall: 1}` in `data/content/world_modules/hero_adventurers.yaml`.
   - At build, one `GuildState` is seeded per world whose compiled buildings include the hall, with that hall's id in its building list and `founded_tick=0`, through the compile path (the same place buildings are built, `compiler.py:661-694`).
   - Prefer catalog `maintenance_shifts: 0` so the hall is coin-neutral (investigation R9). If content needs more, say so in the PR.
   - Regenerate the 4 `resolved/world.resolved.yaml` snapshots.
5. **Presenter and schema.** Add a shaped guild view under `src/api/presenters/` and `src/api/schemas.py`. Ids, ticks and `ended_by` are presented as strings. The dataclass is never returned.
6. Then the JOIN/C1 commits.

**Do NOT touch:**
- `GuildAction.visit` and its dummy id 1000 (`guild.py:119`); the quest path is unchanged.
- `ClanState`.
- `grade_anchors.json` and `tests/simulation_quality/**` before the re-anchor.

**Run-neutral:** no. The hall takes an RNG draw and a tile in 10 world files, so layouts move.
- Measure at the decision-76 floor: 3 worlds × 5 seeds × 5000 ticks per arm, plus every world that holds an affected known entry.
- Re-pin the SimQ cells of the 9 module worlds in this PR, attributed, after the re-anchor.

**Tests (test_plan 8b):**
- `test_guild_state_round_trip`
- `test_two_guild_memberships_lookup_returns_both` (binding)
- `test_no_first_match_guild_lookup`
- `test_guild_record_written_only_by_apply`
- `test_membership_gives_nothing`
- `test_guild_view_is_shaped`
- `test_module_worlds_have_exactly_one_guild_hall` (G7: `urban_political` 1, `crowded_frontier` 1, `frontier_living_world` 0)
- `test_guild_hall_catalog_entry_resolves`
- the determinism and proof-digest tests listed in test_plan

**Docs:**
- ch07 `:300` and `:302`: a guild hall exists in module worlds, and ORG-05 is implemented.
- ORG-05's "Repository evidence: MISSING" in `organizations.md` becomes implemented. Line :186's place text is already settled on this branch.
- `docs/core/state.md`: the new `guilds` field.
- `scorers.py:367-372`: the docstring says no world declares a guild building; update it.
- **New parity row** in `social_narrative.yaml` for ORG-05 membership. Its `test_path` is the new guild record tests.

**Done:**
- module worlds have exactly one guild with its hall, and other worlds have none;
- membership is typed durable state with join, leave and death, applied only by `ApplyPath`;
- lookups return every membership.

### 8c — taking up and leaving adventuring; the four dead death readers (spec points 2, 9; rulings 7738824590 (1), E 7739331577)

**Gate:** merges **only after R3a** (`TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF`). R3a itself merges after the re-anchor. There is no interim state.
- Item 7: independent in code but overlapping in measurement. Measure 8c on a pinned base, not across item 7's merge.
- Leaving depends on **Q2**.

**Steps**
1. **Adventuring candidate** in `src/ai/goals/occupation_change_scorer.py`. Add any `roles.yaml` id with `role_family: adventurer` (`:4, :176`); read the family, never the id. It is offered only when all three hold:
   - (a) the subject knows adventuring work: a posted quest in `state.quest_registry`, or a den or danger lead in `entity.strategic.leads` (KNOW-05);
   - (b) `can_overcome` (`src/engine/appraisal.py:103`) is not False for every known job;
   - (c) the subject's species `wits` band (`content/schema.py:250`) is at least the declared band.

   Also lift 8a's "no HERO-legacy candidate" validator. By then R3a has removed the HERO legacy role.
2. **[PLACEHOLDER Q2] Leaving.** The same decision does it, when another occupation wins or after the declared time with no known work. That time is a new `roles.yaml` field (data). There is no timer, level or roll at birth.
3. **The four dead readers** (rulings E and 7738523355):
   - remove the `entity_role == "HERO"` branch at `significance.py:70` (and its docs at :13, :23, :60), at `culture/deriver.py:89` (doc :12), at `fame/deriver.py:87` (doc :11) and at `belief_institution/deriver.py:146` (doc :134-137);
   - no new payload field;
   - fame keeps reading the existing `quest_completed` deed entries (`fame/deriver.py:44`).
4. **Known gap.** In the 8c PR, file a new todo ticket for "renown from deeds has no reader at death" (ID-02). In ch05 §fame (`05_world_evolution.md` near :736), replace the posthumous-fame row with a `Known gap:` line citing it.

**Do NOT touch:**
- `adventure_scorer.py` and `domains/adventure/scoring.py` (R3's routing rows).
- `filter.py:84` and `calamity.py:103` (R3).
- `evolution.py:99` (`TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE`).
- The movement files.

**Run-neutral:**
- **Steps 3-4 are run-neutral.** Evidence: no `src/` writer of `payload["entity_role"]`. At HEAD, a grep for `"entity_role"` outside `.get(...)` and `[...]` reads finds nothing. The orchestrator copies world-event payloads unchanged (`campaigns/orchestrator.py:648`). Put that grep and its output in the PR.
- **Steps 1-2 are not run-neutral.** Who fights changes. Measure at the decision-76 floor and check G1 and G6.

**Tests (test_plan 8c):** all 13 rows. `test_taking_up_adventuring_grants_no_movement_priority` runs the movement code but does not edit it, and it is only meaningful after R3a. Update the four reader tests to "label adds nothing".

**Docs and parity:**
- SOC-CHRON-001 and WORLD-FAME-001, with before and after statuses in the PR.
- SOC-229: check only.
- ch04 `:710`, `:725`, `:870`, `:923`.
- ch05 `:736`.
- the `name_switch_allowlist.yaml` rows for the four readers drop.

**Done:** the only way into or out of adventuring is the subject's own decision (G1 0; G6 exercised or REPORTED). No reader gives a death more weight for a label. The gap is filed.

### 8d — towns' owner and treasury (spec points 6, 7; ruling C, 7739331577; G4)

**Gate:** independent of item 7 (the rows are people-people rows) and of R3.
- R2 point 3 names the same `world_dynamics.py` lines. The town owner is item 8's, and R2 keeps the MONSTER_HORDE side. Whichever lands second rebases.
- Q3 and Q4 must be answered first.
- Merge after the re-anchor if SimQ moves, which it will, because the town purse changes.

**Steps**
1. **Region owner.** It comes from the town's declared faction, default `town_council`, at:
   - build: `compiler.py:554`, `resolver.py:975`;
   - liberation: `world_dynamics.py:156-157`, including the `"HERO_GUILD"` string written at :157.
2. **Trio and generator.** The trio's faction becomes `town_council` (`hero_adventurers.yaml` population recipes `:13, :18, :23`) and stays occupation `hero`. `generator.py:151` `spawn_hero` gets the town's council faction.
3. **[PLACEHOLDER Q3] Seed move.** `hero_guild`'s starting gold lands in the TOWN_COUNCIL bucket, so G4's difference is 0.
   - Recommended mechanism: content. `hero_guild`'s catalog `legacy_engine_bucket` becomes `TOWN_COUNCIL` (`factions.yaml:9`), so the existing per-bucket sum (`compiler.py:354-378`) puts its seed in `faction_town_council_gold` with no name read.
   - Name the no-council case in a test. A world with `hero_guild` and no `town_council` declared still gets a `faction_town_council_gold` key that holds the seed: no silent drop. There are 0 such worlds today.
4. **Relationship rows.** In `faction_relationships.yaml` (spec §8):
   - drop the 6 twin and self rows;
   - re-key `forest_wardens`↔`hero_guild` to `town_council` (two rows, same axes);
   - drop the 5 redundant `hero_guild` entries in `perspectives.yaml`.

   Before re-keying, list in the PR every reader of the faction axes:
   - `relation.py:156-161, :201-221, :263-269`: hostility, territorial_conflict;
   - `faction.py:201-224`: row existence;
   - `legality.py:225-228` `_declares`: row existence;
   - `region_threat_classifier.py:116-135`, `quests.py:120-143`: label;
   - the metadata presenter: model only.

   The investigation's Q3 found no reader of fear, trust or resource_competition, so the twin mismatch changes no decision (7738824590 note 4).
5. **Text and literals.**
   - `treasury.py:8-10` docstring.
   - Rename the perf literals `"faction_hero_guild_gold"` → the council key (`perf/governance_scenarios.py:54`, `perf/scenarios.py:448`).

**Other writers to the treasuries** (`global_resources[faction_*_gold]`):
- the t0 seed (`compiler.py:377`);
- the `TreasuryTransfer` producers in `src/core/conservation.py:74, :132, :230, :314` (wages, top-ups, tax and fees), keyed by the region owner's bucket;
- the town resolution key table (`town_resolution.py:82`);
- the dead `regional_sovereignty.py:72`. Its int-keyed spelling has no caller, and R3a deletes it.

All live writers key off `owner_faction_id`, so step 1 moves them together. Nothing writes the old key after 8d except the remaining HERO_GUILD-bucket members' idle seed (Q4).

**Do NOT touch:**
- `regional_sovereignty.py` (R3a).
- `region_threat_classifier.py:162` (R2; it already accepts TOWN_COUNCIL).
- `Faction.HERO_GUILD` and the `hero_guild` faction entry, except for its bucket (8e).
- `tests/integration/combat/test_relation_combat_integration.py`: run it, do not edit it (combat file). If it must change, 8d waits for the re-anchor.

**Run-neutral:** no. Coin total is G4. Measure `total_coin` (`treasury.py:75`) arm minus BASE:
- 0 at t0;
- 0 at every tick of the 24,000-tick hunger W window, or the per-tick law from `TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END` if it has landed.

REPORTED, not gated: wages and tax per treasury before and after, including `frontier_living_world`, where the town purse moves from `dwarven_mine_clan`'s seed to `town_council`'s.

**Tests (test_plan 8d):**
- all 9 rows
- the no-council seed test from step 3
- `test_rekeyed_rows_keep_hostility_and_declaration`
- `test_no_reader_of_fear_trust_resource_competition`

**Docs and parity:**
- TOWN-206, WORLD-107, SUB-384 (P0: its `test_path` must pass).
- `regional_sovereignty.md:14`.
- ch03 `:133`: where hero_guild's seed now sits.

**Done:** towns are owned by their council at build and at liberation. The `hero_guild` seed is in the council treasury with total-coin difference 0 at every tick. The no-council case is tested.

### 8e — deletions (spec §4 8e; ruling C)

**Gate:**
- after R2, R3 (including R3a) and item 7's code step (7738824590);
- after the re-anchor if it touches anything off-limits;
- after Q4/Q5.

**Steps**
1. Remove the `hero_guild` faction and `hero_guild_perspective` (`factions.yaml`, `perspectives.yaml`). The faction must hold no seed by then (Q5). Also remove the `hero_guild` entry from `hero_adventurers.yaml` `factions:`.
2. Remove `Faction.HERO_GUILD` (`enums.py:48`) and its mappings:
   - `identity_resolver.py:24`;
   - `content_semantics/faction.py:112-113, :134`;
   - `compiler.py:80-83`;
   - `content/schema.py:297`;
   - the perf and certification fixtures, including `campaigns/runner.py`'s stated HERO_GUILD from 8a0.

   This is only possible once no catalog faction uses the HERO_GUILD bucket, so it waits for R2 to re-bucket `forest_wardens` and `dwarven_mine_clan`. "Deletes only an empty treasury" (ruling C).
3. Do the same for `EntityRole.HERO` only if R3 has removed every reader. Otherwise leave it to R3.

**Do NOT touch:** `legality.py`, `occupancy_snapshot.py` or `combat_rewards.py` enum reads. They are R3's or Q8(a)'s.

**Run-neutral:** yes, if steps 1-2 delete only unread names and empty treasuries. Show it with hash-equal on the 3 gate worlds plus `test_region_owner_sentinel.py`. If Q5 leaves a seed to drop, it is not neutral.

**Tests (test_plan 8e):**
- `test_hero_guild_member_gone`
- `test_region_owner_sentinel` update
- `test_identity_resolver_table` update

**Docs and parity:**
- COMB-303.
- SUB-384.
- `docs/core/entities.md:113-121`.
- `docs/mechanics/migration_debt.md:28`.

**Done:** `Faction.HERO_GUILD` and `hero_guild` are gone with no coin lost. G2 reaches 0 once R3 is in.

## Scope Guards

- **Not in this plan** (R3a's, by ruling A): movement priority, the `regional_sovereignty.py` tax and debuff, the 4 HERO-legacy occupations' `legacy_engine_role`, and STRAT-243.
- **Not in this plan** (R3's): adventure routing, `filter.py:84`, `calamity.py:103`, the occupation scorer's CITIZEN gate and counts (unless Q2 rules otherwise), the birth combat lean, `biological_needs`, the observability occupation labels.
- **Not in this plan:** `evolution.py:99` (TCK-20261203-LEVEL-UP…) and `combat_rewards.py` / HERO_KILL (Q8(a)).
- **No edits** to movement, held-pursuit or combat files, `tests/simulation_quality/**` or `grade_anchors.json` before the re-anchor. A stage's own SimQ moves are re-pinned in its own PR, attributed.
- No feature flag on JOIN or the guild record.
- No membership on the body, in `identity.properties` or in a reason string.
- No first-match guild lookup.
- No new death payload field (ruling E).
- No fixture sweep and no default removal in 8a0 (ruling B).
- `name_switch_allowlist.yaml` is shared with R2, R3 and R3a. Each stage removes only its own rows and rebases on the others.
- `roles.yaml` is shared with R3a: 8a adds the candidate field, 8c adds the leave time, and R3a changes `legacy_engine_role`. Never edit another unit's field.
- §12.4 and milestones 2 and 3 are out of scope.
- Every stage PR is an owner merge (7738523355).
- Behaviour PRs run the `@slow` kit of every test domain they touch, at least `tests/mechanic_scenarios`.

## Dependency Map

| unit | needs before merge |
|---|---|
| 8a0 | #1139 merged (7740252357) |
| 8a | ONE re-anchor, with its own attributed re-pin (it moves SimQ extraction, 7740252357) |
| 8b + JOIN/C1 | ONE re-anchor; Q1, plus Q2's leave half for JOIN step 3 |
| 8c | R3a (which needs the re-anchor); Q2; pinned base versus item 7 |
| 8d | Q3, Q4; re-anchor (SimQ moves); rebase against R2 point 3 |
| 8e | R2, R3 (incl. R3a), item 7 code step, 8d; Q5 |

8a should land before 8c, because 8c's candidate needs the occupation writer. 8b should land before 8d, because both edit `hero_adventurers.yaml`.

## Acceptance Criteria Map

| AC (ticket) | Stages | Verified by |
|---|---|---|
| No decision reads a HERO role or the hero-guild faction as a kind | 8a (no HERO destination), 8c (readers), 8d (town owner), 8e (deletion); the rest is R3/R3a | `test_no_name_switches_in_decision_paths.py` own rows to 0 per stage; G2 total 0 only after R3 and 8e |
| Membership is durable typed state with a lifecycle and tests | 8b, JOIN/C1 | `test_guild_state_round_trip`, the lifecycle tests, `test_two_guild_memberships_lookup_returns_both`, `test_guild_record_written_only_by_apply`, G3, G7 |
| Tests, parity ledger and Bible in the same change | every stage | each stage's Docs/parity line above, checked by `done_checker_static.py` |
| Scope: hero becomes work, through occupation | 8a, 8c | G1, G6 |
| Scope: measured at fold, floor tier | 8b, 8c, 8d (behaviour) | decision-76 floor; hash-equal only for 8a0 and 8e |

AC cross-check:
- The AC wording "hero-guild faction" matches `Faction.HERO_GUILD` and the `hero_guild` id used in the 8d and 8e steps.
- "Membership" matches `GuildMembership` and `AuthoritativeState.guilds` in 8b.
- The field names agree throughout: `occupation_set`, `GuildUpdate`, `ended_by`.

## Rulings received (2026-12-15)

rpg-planner (u24) #634 7740252357 (at 021529bc4) and the owner's Q1 decision #1093 7740529631. The comments govern; this is the index.
- **Q1 (owner): A.** Adventurer-family occupations declare a guild affinity in content. The brain scores joining against its other goals, and the starting trio are not pre-seeded as members. JOIN steps 1 and 3 are unblocked on design. JOIN still merges after the re-anchor.
- **Q2: A.** 8c adds only the additive gate "or occupation is adventurer-family". It reads the family, never the id; R3 rebases.
- **Q3: A.** Re-bucket hero_guild to TOWN_COUNCIL. The no-council case is a test, not a build refusal.
- **Q4: confirmed.** The wardens' and dwarves' seeds stay idle. The wage and tax shift is REPORTED, naming frontier_living_world. R2 re-buckets them. 8e cannot delete Faction.HERO_GUILD before R2.
- **Q5: A, provisional.** A typed module seed field at 8e, re-confirmed at 8e dispatch.
- **Q6: yes.** 8c steps 3-4 go as an early PR before R3a. They need hash-equal proof on the 3 gate worlds at s42, plus the "entity_role" writer grep and its output in the PR. They wait only on #1139.
- **Ruling B:** accepted as planned. Dropping test_an_unstated_faction_is_refused_at_build is fine.
- **Gates:** 8a0 merges after #1139. 8a merges after the re-anchor, with its own re-pin. The rest are as in the Dependency Map.
- **R3a:**
  - The held-pursuit P1 = TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN = PR #1139.
  - The low-hp +100 term stays.
  - The 4-occupation reading is confirmed; roles.yaml is unchanged in R3a.
  - Code starts after #1139 merges; it merges after the ONE re-anchor, with its own re-pin.
- **Re-anchor order:** the 5-cell SimQ trace ticket (#1093 7740267040) closes before the ONE re-anchor.

## Unresolved Questions (for u24, via lead-planner-u24)

1. **Q1, why a person joins** (blocks JOIN steps 1 and 3). ORG-05 says "by its own decision" and Q3 says the guild gives nothing, but the spec gives the scorer no motive. Options:
   - (A) a declared content affinity on the occupation, e.g. `roles.yaml` adventurer-family entries declare that they seek a guild. Before 8c, only the starting adventurers join; after 8c, anyone who takes up the work does. Leaving follows losing that occupation.
   - (B) any adult who knows a hall may join at a flat low utility.
   - (C) no join scorer until a guild declares something; the record exists and G3/G7 are proven by tests only.

   **Recommend A.** It is declared property, not a name, and it gives G6 and G3 real traffic in module worlds. The starting trio are not pre-seeded as members, because G3 requires a join decision for every record.
2. **Q2, leaving adventuring past the CITIZEN gate** (blocks 8c step 2). `occupation_change_scorer.py:33` returns 0 for any non-CITIZEN, so an adventurer can never re-decide and could never leave. The gate is R3's row (R3 point 2, last bullet). Options:
   - (A) 8c adds only the additive gate "or the subject's occupation is adventurer-family", and the rest of the re-key stays R3's;
   - (B) 8c waits for R3's full re-key.

   **Recommend A.** It is narrow, and R3 rebases.
3. **Q3, how the seed moves, and the no-council case** (blocks 8d step 3; ruling C). Starting gold is a single content default with no per-faction field (`resolver.py:1000`). Options:
   - (A) re-bucket `hero_guild` to TOWN_COUNCIL in the catalog. G4 is 0 by construction, and a world with no council still gets the key holding the seed;
   - (B) a typed module-level seed declaration moved to the council;
   - (C) a build-time refusal of a world with `hero_guild` and no council.

   **Recommend A, with a test for the no-council case.** C is a fallback if u24 wants that case to be an error. Today there are 0 such worlds.
4. **Q4, the other HERO_GUILD-bucket members** (8d and 8e). `forest_wardens` and `dwarven_mine_clan` also seed `faction_hero_guild_gold`, in 8 worlds including gate world `frontier_living_world`. After 8d, towns no longer draw that purse, so their seeds sit idle (G4 still 0) and the town purse there changes source. **Recommend:** leave their seeds in place, REPORT the wage and tax shift, and leave their re-bucketing to R2. This means 8e cannot delete `Faction.HERO_GUILD` until R2 does that. Confirm that this fits "8e after R2".
5. **Q5, deleting `hero_guild` at 8e drops its seed** under Q3 A. With Q3 A, after 8d the faction has no treasury of its own, but its declaration still adds 1 vault default to the council bucket. Deleting it lowers the t0 total in the 10 module worlds. Options:
   - (A) at 8e, a typed module seed field keeps the amount;
   - (B) accept the t0 change as REPORTED under an owner merge.

   **Recommend A.** It honours ruling C's "no coin lost". This is decided at 8e dispatch and does not block earlier stages.
6. **Q6 (optional), split 8c's dead-reader removal ahead of R3a.** Steps 3-4 grant no privilege and are run-neutral. Ruling 7738824590 (1) is about the adventuring candidate. **Recommend:** allow them as an early PR only if u24 says so. Otherwise they wait with 8c.

## Anti-Drift Notes

- The spec's "`BuildingType.GUILD`" does not exist. Use the catalog id (investigation, "Conflicts" item 1).
- `can_overcome` lives in `src/engine/appraisal.py`, not `power.py`.
- 8a0's proof is hash-equal; 8b, 8c and 8d need the decision-76 floor. Do not swap them.
- `RegionalSovereigntyService` has no caller. Do not "fix" its int-keyed treasury spelling in 8d; R3a deletes it.
- Do not copy `ClanState`'s flat member set or its first-match lookup.
- Do not move the quest visit's `town_hall` target.
- 8d renames an owner. It never mints or drops coin, and every one of the four `conservation.py` producers follows the owner's bucket.
