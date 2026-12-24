---
status: active
layer: architecture
authority: P1
audience: agent
tags: [architecture, world, roadmap]
last_verified: "2026-12-15"
---

# Milestone 1 kernel spec: item 8

Item 8: the hero is work, and the guild is a membership (decision 63). Ticket: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP.

Drafted for rpg-planner on 2026-12-15, before the item's code. All code facts were re-checked at origin/main `150f27a67` by grep and reading. Nothing was run.

## 1. Purpose and sources

This file holds item 8's kernel spec, its stages, its own-job counts, the inventory of name reads, and the doc rows each stage moves. The catalog holds the rule text (section 2).

- **Accepted rule text (the base):** `agent-working/stored_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/inputs/rpg-designer-item8-rule-text-accepted-v2.md`, sha256 `3bd182b9`. It is on branch `evidence/item8-rule-text-inputs` (commit `f17b43ae7`, never merged). It supersedes draft 2 (`rpg-designer-item8-rule-text-draft2.md`, sha256 `45f599a7`) for everything except the own-job counts G1-G6 (draft 2 section 4). The owner ask is `item8_hero_work_guild_membership_owner_ask.md` (sha256 `4a3aa0e5`) in the same folder.
- **Owner answers:** #1045 7332882672, 2026-12-02. The recommended option on Q1-Q6 (Q7 folded into item 7's question D).
- **Dispatch yes for the item:** #1093 7737836215.
- **Rulings on order and scope:** rpg-planner, #634 7738523355.
  - Item 8 owns: membership (the guild record), the adventurer occupation writer, the town and treasury owner re-key, the guild building content, and the 4 death readers (`significance.py:70`, culture `deriver.py:89`, fame `deriver.py:87`, belief_institution `deriver.py:146`).
  - Everything else in the inventory is item 6 stage R3's (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES), cited here, not folded in. TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE stays its own ticket.
  - The stages need no separate owner asks. Every stage PR is an owner merge. A new design question (section 9) still goes to the owner through the leads.

## 2. Catalog text (already on main)

The accepted text is in the catalog. This file does not repeat it.

| Rule | Where on main (150f27a67) | accepted-v2 |
|---|---|---|
| ID-02, amendment "adventuring is work like any other" | `docs/world_rules/foundations/identity.md:77-80` | 1a |
| ORG-05, "a guild is an organization people join and leave" | `docs/world_rules/institutions-politics/organizations.md:180-186` | 1b |
| Amendment, "a town is held by its own council" | `docs/world_rules/institutions-politics/politics-authority.md:168-170` | 1c |
| Amendment, "who chooses its growth" (Q6) | `docs/world_rules/capability-progression/capability-progression.md:61-63` (PROG-01, added with this file) | 1d |
| CONFLICT-03 / decision 47: unchanged | `docs/world_rules/capability-progression/conflict-combat.md` | 1e |

- The Q6 amendment is new in this change. It sits under PROG-01's repository evidence, which named the HERO split. That evidence is kept and dated, because it is still what the code does.
- `organizations.md:186` still says "Where a person joins is open: it goes to the owner with item 8's code stage 8b". The ruling (#634 7738523355) settles it as content within Q4, with no owner ask (point 5 below). That line is stale. It is not edited here; it should change with stage 8b or the next docs change.

## 3. Kernel spec

Points 1-10 are accepted-v2 section 2, with line numbers moved to 150f27a67. Point 5's open question is replaced by the ruling.

1. **Occupation as a live field.** `IdentityUpdate.occupation_set: Optional[str]` (`src/core/updates.py:171`; typed, appended last). CHANGE_OCCUPATION (`src/engine/intent/action_intent.py:283`) and coming of age write it. Destinations come from content (`roles.yaml` ids), never EntityRole. `role_set` stays until its readers are gone (R3). It is written from the occupation's declared legacy role, in one direction only.
2. **Taking up and leaving adventuring** (Q1 A). The occupation-change decision gains an adventuring occupation as a candidate when all three hold:
   - the subject KNOWS of adventuring work (a posted quest, a lead to a den, a bounty: KNOW-05 knowledge);
   - Item 2's one power judgement isn't "cannot overcome" for all of it;
   - its wits band is enough to take a bargain (content).
   Leaving: the same decision, when another occupation wins, or after a declared time (data) knowing of no such work. No timer, level or roll at birth.
   - **Which occupation is "adventuring":** a `roles.yaml` entry whose `role_family` is `adventurer`. At 150f27a67 that is `hero` (`data/content/social/roles.yaml:2-4`) and `hunter` (`:174-176`). It is read as a declared property, never the id "hero" (decision 46).
3. **Starting adventurers** (Q2 A). The hero_adventurers module's bodies keep occupation `hero` from the build, as declared past. The module is in 10 world files, 14 mentions (crowded_frontier, frontier_marches, hero_guild_routing, lifecycle_full_coverage_world, simq_routing_test, urban_political, and four unit_information / unit_selfmodel worlds, twice each); re-counted at 150f27a67, unchanged. A newborn has no occupation. Campaign runner actors (`domains/campaigns/runner.py:50`, occupation "hero") and carried survivors keep theirs, by the same declared-past rule.
4. **Adventure routing** (adventure_scorer). The cognition profile stays the gate. The `EntityRole.HERO` fallback (`adventure_scorer.py:64-65`) goes. The x1.10, the capability match and the COMMISSION_QUEST urgency +3.0 re-ground to the adventuring occupation (point 2) and the quest's required skills. The capability match's `traits split by ':'` is a name read (inventory). Per the ruling, these reader rows are R3's (R3 point 2, "Adventure capability matching for heroes only"); item 8 cites them.
5. **The guild record** (Q3 A). `GuildState` in `AuthoritativeState.guilds` (shaped like `ClanState`): guild_id, name, building ids, founded_tick, dissolved_tick, and members `GuildMembership(entity_id, joined_tick, left_tick, closed_by ∈ {LEFT, DEATH, DISSOLVED})`. The guild owns the list; the body holds nothing.
   - Join: a completed visit at a guild building whose objective is JOIN. Leave: the person's own decision. DEATH: in the tick of the death record.
   - It gives nothing (Q3). The counter serves anyone. Presenter views are shaped.
   - **Where one joins (ruled, #634 7738523355):** at the guild hall (`BuildingType.GUILD`, `src/town/buildings.py:11`) that the hero_adventurers module declares as content in stage 8b. A world without the module has no guild. **The town_hall fallback is not taken:** under Q4 the council owns the town and the guild owns only its building, so joining at the town hall would make the council's building the guild's place (accepted-v2 C2). G7 settles which worlds have a guild.
   - **C1 (ruled):** The guild visit path is ON in every kernel run unless the run sets it OFF: `Kernel.__init__` copies the registry defaults into `state.feature_flags` (corrected 2026-12-22; the earlier text said OFF). 8b and 8c must not depend on `ENABLE_GUILD_QUEST_GENERATION`. 8b's join did, through a score tie; fixed by TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES.
   - reading (drafter): world modules already declare buildings as a `buildings:` map (e.g. `frontier_village_core.yaml:26-31`, `town_hall: 1`). So the guild hall is likely one `guild: 1` line in `hero_adventurers.yaml`, if the build maps that name to `BuildingType.GUILD`. 8b checks that.
   - reading (drafter): today's guild visit targets the nearest `town_hall` (`scorers.py:369-390`) and `GuildAction.visit` uses a dummy building id 1000 (`src/town/guild.py:119`). The JOIN objective needs the guild hall. Whether the existing quest visit also moves to the guild hall is not in the accepted text. I read 8b as leaving the quest visit's target alone; rpg-planner may rule otherwise.
6. **The towns' owner** (Q4 A). Region ownership at build (`compiler.py:554`, `resolver.py:975`), at liberation (`world_dynamics.py:156-157`) and the treasury key (`src/core/treasury.py:23-25`, keyed by the Faction bucket) read the town's declared faction (default `town_council`), never `Faction.HERO_GUILD`. Purse amounts are kept (G4). The treasury's bucket debt stays M2's.
7. **The hero-guild faction's bodies** (hero_adventurers' trio per world, `data/content/world_modules/hero_adventurers.yaml:9-25`): their faction becomes the town's council. Occupation `hero` is kept (point 3). Relationship rows: section 8.
8. **Zero defaults.** `IdentityComponent.role = 0` (HERO) and `faction = 0` (HERO_GUILD) (`src/core/state.py:598-599`) lose their meaning-bearing default. Builders state a faction; the default is none/neutral, checked at build.
9. **The death and label readers** (Q5 A).
   - Item 8's own (ruling): chronicle `hero_bonus` +0.3 (`src/domains/chronicle/significance.py:70`), culture (`src/domains/culture/deriver.py:89`), fame posthumous (`src/domains/fame/deriver.py:87`), belief_institution (`src/domains/belief_institution/deriver.py:146`) read `entity_role == "HERO"`. Removed. Fame and belief read deeds and public reputation for everyone.
   - Cited to R3: `perception/filter.py:84` (`signal.kind == "HERO"/"MONSTER"`: dead, since kind is species; removed). `world/calamity.py:103` (`occupation == "hero"`: category 2, a subject of standing; removed until standing exists).
10. **Level-up points** (Q6 A). `evolution.py:99` (was :94 at 8402940ff) `role == HERO` becomes "wits band medium or more". Which kinds that is comes from species content at the code step, listed in the PR. Per the ruling this code is TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE's, not folded in. reading (drafter): G8 is measured where that ticket lands.

## 4. Stages

Accepted-v2 point 11: 8a0, 8a, 8b, 8c, 8d, 8e, "all after Item 2 and item 7's code step". Item 2 has not started (rpg-planner u24 ruling, #634 7762636893; an earlier version of this line said it was done). Owner #1093 7762651855 (A): dispatch 7737836215 replaces point 11's gate, so item 8 stages merge after the held-pursuit P1 (#1139) and the ONE re-anchor and do not wait for item 2 or item 7's code; a stage that reads hostility or power judgement (none is planned) still waits for item 2's seam. Item 7 (TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS) has accepted rule text (CONFLICT-05, owner #715 6985558474) but no dispatched code step. It is held behind M1 item 4 slices S2b/S3, SPLIT-INTELLIGENCE-PY and the legality ceiling.

What item 7's code step changes (from its ticket): monster kinds declare `fight_reasons`; for any pair with a non-people kind the declared reason is the only hostility source; `species_relations.yaml` loses its 10 monster entries; people-people hostility stays faction-based. Goblin, orc and lizardfolk are people-kinds (`keeps_coin_and_trades`), so their faction rows stay.

Off-limits until the one SimQ re-anchor merges: movement, held-pursuit and combat files, and `tests/simulation_quality/fixtures/grade_anchors.json`.

Every dependency read below is **reading (drafter)**. rpg-planner rules on each.

### 8a0. Zero defaults (point 8)
- **Scope:** `IdentityComponent.role`/`faction` lose the 0 = HERO / HERO_GUILD default; builders state a faction; checked at build. G5.
- **Files:** `src/core/state.py:598-599`, the builders that rely on the default, `src/certification/scenarios.py` and `src/perf/scenarios.py` fixtures (state role/faction explicitly).
- **Item 7:** independent **if** G5's static check finds no body that relies on the default. Then nothing changes faction at run time. If some body does rely on it, its faction moves from hero_guild to none, which changes monster hostility toward it while monster hostility still reads factions. Then it waits for item 7.
- **R3:** same condition. A body relying on role 0 holds HERO privileges (movement priority 100, `legality.py:520`); losing them is an R3 change. Independent only if G5 shows zero such bodies.
- **Off-limits files:** none, unless a defaulted body is built inside a movement or combat fixture.

### 8a. Occupation writer (point 1)
- **Scope:** `IdentityUpdate.occupation_set`; CHANGE_OCCUPATION and coming of age write it from content ids; `role_set` follows from the declared legacy role.
- **Files:** `src/core/updates.py:171`, `src/engine/patches.py:221` (IdentityPatch apply), `src/engine/intent/action_intent.py:283-305`, `src/ai/coming_of_age.py`, `src/ai/goals/occupation_change_scorer.py`.
- **Item 7:** independent. It writes occupation and reads no hostility.
- **R3:** independent. `role_set` keeps being written, so R3's role readers see what they see today.
- **Off-limits files:** none.

### 8b. Guild record and the guild hall content (point 5)
- **Merge order (ruled, #634 7738824590):** the code may proceed, but it merges after the ONE SimQ re-anchor.
- **Scope:** `GuildState` / `GuildMembership` in `AuthoritativeState.guilds`; JOIN objective at the guild hall; leave; DEATH end; presenter views; one guild hall (`BuildingType.GUILD`) in `hero_adventurers.yaml`. G3, G7. C1 applies.
- **Files:** `src/core/state.py` (new field), a new guild-record module, `src/engine/pipeline_phases/guild_visit.py`, `src/town/guild.py`, `src/ai/goals/scorers.py` (the JOIN target), `data/content/world_modules/hero_adventurers.yaml`, a presenter and schema.
- **Item 7:** independent. Membership and a building read no hostility.
- **R3:** independent. No role read.
- **Off-limits files:** none touched. But a new building in 10 worlds changes layout, so paths and SimQ grades may move. If the grades move, it needs the re-anchor; `grade_anchors.json` is not edited here.

### 8c. Taking up and leaving adventuring, and the death readers (points 2, 9)
- **Scope:** the adventuring candidate in the occupation-change decision; leaving; the 4 death readers (item 8's own). G1, G6. Point 4's routing readers, `filter.py:84` and `calamity.py:103` are cited to R3.
- **Files:** `src/ai/goals/occupation_change_scorer.py`, `data/content/social/roles.yaml` (declared leave time), `src/domains/chronicle/significance.py`, `src/domains/culture/deriver.py`, `src/domains/fame/deriver.py`, `src/domains/belief_institution/deriver.py`.
- **Item 7:** independent in code. Adventuring work means dens and bounties, and item 7 changes which monsters fight whom, so both change who fights. That is a measurement overlap, not a code one: measure 8c on a pinned base, not across item 7's merge.
- **R3 (ruled, #634 7738824590): 8c merges only after R3 removes the HERO movement priority and the hero-only tax.** Point 1 writes `role_set` from the occupation's legacy role, and both adventuring occupations declare `legacy_engine_role: "HERO"` (`roles.yaml`, hero and hunter `:180`). Before R3, a person who takes up adventuring would gain those privileges by choosing the work, against ID-02 ("the word names no power") and Q5 A. No interim state ships. The plan names the R3 stage 8c needs.
- **Off-limits files:** none. Adventure routing (`adventure_scorer.py`, `domains/adventure/scoring.py`) is R3's and is not touched here.

### 8d. Towns' owner and treasury (points 6, 7)
- **Scope:** region owner at build and liberation, the treasury key, the trio's faction, the faction relationship rows (section 8). G4, with the 24,000-tick hunger W window.
- **Files:** `src/worldbuilding/compiler.py:554`, `src/worldassembly/resolver.py:975`, `src/engine/world_dynamics.py:156-157`, `src/core/treasury.py`, `src/world/region_threat_classifier.py:162` (cited: "settled" = a town region's owner), `src/systems/world_systems/generator.py:151`, `data/content/world_modules/hero_adventurers.yaml`, `data/content/social/faction_relationships.yaml`, `data/content/social/perspectives.yaml`.
- **Item 7:** independent in code. The rows it re-keys are people-people rows (goblin_warband is a people-kind), which item 7 leaves faction-based. The trio's hostility from monster factions: no monster-faction row names hero_guild (section 8), so no change either way.
- **R2/R3:** item 6 stage R2 point 3 names the same lines (`world_dynamics :155/:159`, region-owner literals). Ruling: the town owner is item 8's. R2 keeps the MONSTER_HORDE side. Whichever lands first, the other rebases. Independent of R3.
- **Off-limits files:** none. `regional_sovereignty.py:48, :82` (hero-only tax, conquered debuff) are R3's and are not touched.

### 8e. Deletions
- **Scope:** item 8's leftovers once nothing reads them: `Faction.HERO_GUILD` (`src/core/enums.py:48`), the `hero_guild` faction and `hero_guild_perspective`, the name mappings that only fed them.
- **Files:** `src/core/enums.py`, `src/entities/identity_resolver.py:15, :24`, `src/content_semantics/faction.py:112-134`, `src/worldbuilding/compiler.py:57-58, :82-83`, `src/content/schema.py:297`, `data/content/social/factions.yaml`, `perspectives.yaml`, perf and certification fixtures.
- **Remove with the faction** (from stage 8d, 2026-12-22):
  - `hero_guild` in the `wild_beast_pack` and `swamp_tribe` lists of `perspectives.yaml`, and `test_a_body_still_built_as_hero_guild_and_a_wolf_or_a_lizardfolk_are_enemies_both_ways` (`tests/unit/world/test_council_people_and_their_relations.py`);
  - the `hero_guild: 0.4` tension override in `data/worlds/lifecycle_full_coverage_world/world.yaml`, where the faction has no members left: the resolver refuses an override for an unknown faction;
  - the five files that build bodies as `Faction.HERO_GUILD` in code, on no module path: `src/perf/scenarios.py`, `src/observability/readiness/harness.py`, `src/certification/scenarios.py`, `src/domains/campaigns/runner.py`, `src/testing/scenario_runner.py`;
  - the `adventurer_hero` archetype's `faction: "hero_guild"` in `data/content/entities/entity_archetypes.yaml`.
- **Item 7:** indirect. The legacy faction bucket (`faction.py`) retires in R2, and R2's MONSTER family moves to declared data in step with item 7. So 8e comes after item 7 through R2.
- **R2/R3:** depends on both. `EntityRole.HERO` itself is R3's to delete (legality, occupancy, combat_rewards, builder, biological_needs readers).
- **Off-limits files:** yes if it deletes enum members that `legality.py`, `occupancy_snapshot.py` or `combat_rewards.py` read. Those are R3's anyway. 8e stays out of them and waits for the re-anchor if R3 has not removed those reads.

## 5. Own-job counts (fixed before data)

HARD unless REPORTED. 3 gate worlds x s42, spied plus twin (draft 2 section 4).

- **G1** adventuring occupations set by anything but the subject's own decision (or the declared start): 0.
- **G2** readers of `EntityRole.HERO` or `Faction.HERO_GUILD` in decision paths: 0 (the ratchet's rows).
- **G3** memberships with no join decision, or living in the record of a dead person after its death tick: 0. Two open records of one person in one guild: 0.
- **G4** coin: total unchanged by 8d (treasury renamed, never minted or lost). Difference 0 at t0 and every tick against BASE's total.
- **G5** a body built without a stated faction or occupation reads as a hero of the guild: 0 (static and at t0).
- **G6** (NOT EXERCISED is never a pass) at least one person takes up and one leaves adventuring in the three worlds at W; else REPORTED as not exercised.
- **G7** (8b) every gate world with the hero_adventurers module has exactly one guild with a building; others none.
- **G8** (Q6) a body below the wits band holding unspent points after a level-up: 0.
- **REPORTED:** adventurers per world per day, quests accepted per occupation, wages and tax per treasury before and after, guild visits by members and not, deaths by cause.
- reading (drafter): G2 can only reach 0 after R3 and 8e. Each earlier stage counts its own rows only.

## 6. Inventory of name reads, re-verified at 150f27a67

From accepted-v2 5a (inspected at 8402940ff). Every site was re-grepped at 150f27a67. Same grep at both commits: 24 `EntityRole.HERO` lines and 30 `HERO_GUILD` lines in `src/` (accepted-v2 wrote 26 and 26: a counting difference, not a code change; the only diff between the commits at these sites is `combat_rewards.py`'s table shape).

Categories: 1 privilege / 2 re-ground / 3 naming / D dead / B build-time / T test-and-perf fixture. Owner: 8 = item 8, R3 = cited.

| site (150f27a67) | read | cat | owner |
|---|---|---|---|
| `ai/goals/adventure_scorer.py:64-65` | role HERO fallback + role def "hero" | 2 (point 4) | R3 |
| `domains/adventure/scoring.py:229, :456` (+doc :112) | capability match, x1.10, x0.5 for non-HERO | 2; the x0.5 is 1 | R3 |
| `engine/evolution.py:99` (was :94 at 8402940ff) | hero gets points | 2 (point 10) | TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE |
| `engine/legality.py:520`, `engine/occupancy_snapshot.py:33` | movement priority | 1, removed | R3 (off-limits) |
| `world/regional_sovereignty.py:48, :82` | hero-only tax, conquered debuff | 1, removed | R3 |
| `world/environment.py:83` | stronghold aura | D | R3 |
| `systems/world_systems/routine.py:121` (was :140 at 8402940ff) | HERO+QUEST boost | D | R3 |
| `core/builder.py:709` (+doc :690) | birth combat lean, both parents HERO | 1 | R3 |
| `engine/biological_needs.py:42` | `_PERSON_ROLES` | 2 (is_person) | R3 |
| `engine/combat_rewards.py:46-50` (was :42-47 at 8402940ff; now `_RewardBase`), `:14`, `:47` `RewardCategory.HERO_KILL` | reward class by role | 2 (owner Q8(a): defeated body's band and level) | item 2 / R2 (off-limits) |
| `core/state.py:598-599` (was :593-594 at 8402940ff) | zero defaults | point 8 | 8 (8a0) |
| `engine/world_dynamics.py:156-157`, `worldbuilding/compiler.py:554` (was :553 at 8402940ff), `worldassembly/resolver.py:975` | town owner (`:157` also writes the string "HERO_GUILD") | point 6 | 8 (8d) |
| `content_semantics/faction.py:112-113, :134`, `content_semantics/role.py:24-25, :65`, `worldbuilding/compiler.py:57-58, :82-83` (was :56-82 at 8402940ff) | string-to-bucket mapping ("HERO" in name) | B | R2/R3; 8e for HERO_GUILD |
| `entities/identity_resolver.py:15, :24` | enum-to-name table | 3 | 8e / R3 |
| `world/region_threat_classifier.py:162` | HERO_GUILD or TOWN_COUNCIL as "settled" | 2: a town region's owner | R2 (cited by 8d) |
| `systems/world_systems/generator.py:151` | spawn_hero: role HERO, faction HERO_GUILD, occupation "hero" | 2: faction = the town's council | 8 (8d) |
| `domains/chronicle/significance.py:70` (+doc :13, :60), `domains/culture/deriver.py:89` (+doc :12), `domains/fame/deriver.py:87` (+doc :11), `domains/belief_institution/deriver.py:146` | death payload role | point 9 | 8 (8c) |
| `domains/perception/filter.py:84` | kind "HERO"/"MONSTER" | D | R3 |
| `world/calamity.py:103` | occupation "hero" | 2 | R3 |
| `observability/event_shapers.py:342` (was :339 at 8402940ff), `observability/extraction/combat.py:83` | `occupation_of(...) == "hero"` reporting labels | 3; a measure must not split by it | R3 |
| `systems/social_systems/party_composition.py:63` | kind in ("hero","ranger","hunter","scout"), read through `occupation_of()` | 2 (live, not dead: `score()` :196 → `score_role_diversity()` :84 → `infer_party_role()`, called from `domains/adventure/generator.py:140` and `systems/world_systems/groups.py:395`; corrected 2026-12-17 after rpg-planner (u24) flagged it from item 6's inventory, re-verified at 3f6c92358). 8a's occupation writer changes which party role a body gets here. | R3 |
| `content/schema.py:315` (was :303 at 8402940ff), `content/reference_graph.py:134` (was :130 at 8402940ff) | legacy role validators | B | R3 |
| `certification/scenarios.py` (8 lines), `perf/scenarios.py` (10 lines), `perf/governance_scenarios.py:34` | fixtures | T | 8a0 / 8e |

Sites not in accepted-v2's table (new to this inventory; all were present at 8402940ff too):

| site (150f27a67) | read | cat | owner |
|---|---|---|---|
| `content/schema.py:297` | `valid_buckets = {"HERO_GUILD", ...}` faction bucket validator | B | 8e / R2 |
| `core/treasury.py:23-25` (+doc :9) | treasury key from the Faction bucket name, so the hero guild's purse is `faction_hero_guild_gold`-shaped | point 6 | 8 (8d) |
| `perf/governance_scenarios.py:54`, `perf/scenarios.py:448` | `"faction_hero_guild_gold"` treasury key literal | T | 8d (rename with the key) |
| `core/enums.py:48` | `HERO_GUILD = 0` | B | 8e |
| `ai/goals/scorers.py:369-390` | guild visit targets `town_hall` | C2 (not a name read) | 8 (8b reads it) |
| `town/guild.py:119` | dummy guild building id 1000 | C2 | 8 (8b) |
| comments only: `content_semantics/relation.py:236`, `engine/legality.py:52`, `ai/goals/adventure_scorer.py:30`, `observability/event_shapers.py:301` | mention hero_guild | none | none |

**OPEN (R3 step 1, not item 8):** the CITIZEN, WORKER, GUARD, SHOPKEEPER rows of the probe.

## 7. Parity rows and Bible lines

### Parity rows (accepted-v2 5e)
Re-grepped at 150f27a67 for `EntityRole.HERO`, `HERO_GUILD`, `hero_bonus` and `entity_role ... HERO`: the same 10 rows, no new one. All 10 are `verified` today. Statuses move at the code steps. Each stage's PR lists its rows with before and after.

| row | file | stage (reading, drafter) |
|---|---|---|
| COMB-280 | combat_movement.yaml | R3 / item 2 (kill reward) |
| COMB-303 | combat_movement.yaml | 8e (identity resolver table) |
| SOC-229 | social_narrative.yaml | check at 8c |
| SOC-260 | social_narrative.yaml | R3 (birth combat lean) |
| SOC-CHRON-001 | social_narrative.yaml | 8c (hero_bonus) |
| STRAT-243 | strategic_cognition.yaml | R3 (adventure eligibility) |
| SUB-384 | substrate.yaml | 8d / 8e (compiler) |
| TOWN-206 | town_resource.yaml | 8d (treasury owner) |
| WORLD-107 | world_dynamics.yaml | 8d (HERO_GUILD takeover) |
| WORLD-FAME-001 | world_dynamics.yaml | 8c (posthumous fame) |

reading (drafter): STRAT-243's text cites `AdventureDecisionPhase.apply()`, and no class of that name is in `src/` at 150f27a67. The row may be stale already. Its PR should re-check it.

### Bible lines (accepted-v2 5d), re-checked at 150f27a67
All edits in 5d are already on main. No edit is left for this file.

| line (150f27a67) | BEFORE (accepted-v2) | AFTER, on main now |
|---|---|---|
| ch04 `04_strategic_cognition.md:710` (was :689) | "### 6.7 QUEST_OPPORTUNITY — HERO Capability Matching" | "### 6.7 QUEST_OPPORTUNITY — Capability Matching for adventurers (until item 8 stage 8c: by EntityRole.HERO)" |
| ch04 :720-723 table, note at :725 (was :697-702) | table only | table HOLDS; the line "Item 8 (owner 2026-12-02, #1045 7332882672): the HERO rows re-ground ... (category 1)." is at :725 |
| ch04 :870 (was :847) | "Entity is `EntityRole.HERO` \| QUEST_OPPORTUNITY \| x1.10" | "Entity's occupation is an adventuring one (`EntityRole.HERO` until item 8 stage 8c) \| `QUEST_OPPORTUNITY` \| `final_score × 1.10`" |
| ch04 :923 (was :900) | "`HERO` \| QUEST_OPPORTUNITY \| COMMISSION_QUEST \| +3.0" | "`HERO` (an adventuring occupation from item 8 stage 8c) \| ... \| `+3.0`" |
| ch04 :1972 (was :1948) | "preserves a *hero's* progression" | "preserves a survivor's progression" |
| ch07 `07_social_political_dynamics.md:300` | (no ORG-05 line) | "ORG-05 (accepted 2026-12-02) is the membership rule; it is not implemented (item 8 stage 8b)." |
| ch07 :302 | "gated by `ENABLE_GUILD_QUEST_GENERATION`, default ON" | "gated by `ENABLE_GUILD_QUEST_GENERATION`: registry default ON, but the phase and `GuildNeedScorer` read the run's own `state.feature_flags` with an OFF fallback ..."; and "(no world declares a guild building; visits go to the nearest `town_hall`)" |

Stage 8b changes ch07 :300 and :302 again (a guild hall exists in module worlds). 8c changes the ch04 rows.

## 8. faction_relationships and perspectives (accepted-v2 5f), re-checked at 150f27a67

`data/content/social/faction_relationships.yaml` has 8 rows naming hero_guild (14 mentions).

| row (line) | town_council twin | hostility | action at 8d |
|---|---|---|---|
| hero_guild_to_goblin (:165), goblin_to_hero_guild (:175) | yes, both ways | high = high | drop |
| merchants_to_hero_guild (:749), hero_guild_to_merchants (:759) | yes, both ways | none = none | drop |
| hero_to_town (:293), town_to_hero (:303) | becomes a self-pair | none | drop |
| forest_wardens_to_hero_guild (:707), hero_guild_to_forest_wardens (:718) | none | none, trust high | re-key to town_council (two new rows, same axes), so the wardens' alliance is kept; listed with its effect |

- Hostility matches on every twin, as accepted-v2 says. **reading (drafter): the other axes do not all match.** goblin_warband→hero_guild has fear high; →town_council has fear medium. hero_guild→goblin_warband has resource_competition medium; town_council→goblin_warband has high. hero_guild↔merchant_league has trust high; town_council↔merchant_league has trust medium. If any decision reads fear, trust or resource_competition, dropping the hero_guild rows changes how goblins and merchants treat the trio. 8d checks who reads those axes and lists the effect.
- `perspectives.yaml`: `hero_guild_perspective` (:3-4) goes with the faction. The 5 group lists naming hero_guild (:19, :29, :38, :48, :58) all also name town_council: drop, no change. **Changed 2026-12-22 (rpg-planner, stage 8d):** the entries for `wild_beast_pack` and `swamp_tribe` stay until 8e. No relationship row covers those pairs, so dropping the word made the faction lookup of these two stop counting a body still built as `HERO_GUILD` as an enemy. For wolves the lookup decides no fight: a compiled wolf (a body with a diet, in a wild faction) is judged by appraisal.

## 9. Design question (c), ruled: more than one membership of the same kind of organization

**Ruled A** (rpg-planner, 2026-12-15, #634 7738824590, applying accepted ORG-02; not an owner question). Recorded in `organizations.md`, open question 1.
- A person may hold memberships in two different guilds at once, unless an organization declares exclusivity as one of its own terms. No guild declares it in M1, and G7 gives at most one guild per world, so the case cannot occur in M1.
- Binding: each guild owns its member list. Lookups return all of a person's memberships, never the first match. A test covers a person with two memberships. Nothing copies the clan's `find_clan_id_for_entity()` first-match pattern (`organizations.md:89-92`).
- Not taken: B, a world law forbidding it (it would have needed the owner); C, leaving it open.

## 10. HERO_KILL

Not open. `m1_kernel_spec_items_2_6.md:280` (R2 point 4) sends the kill reward to owner Q8(a), #715 6937049127: experience and gold are keyed to the defeated body's power band and level (memo row 98; `conflict-combat.md:221`). `RewardCategory.HERO_KILL` is still in code (`src/engine/combat_rewards.py:14, :47`). It is not item 8's: it goes with Q8(a)'s code step, and `combat_rewards.py` is off-limits until the re-anchor either way.
