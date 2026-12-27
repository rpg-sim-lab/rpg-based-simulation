---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE
artifact_type: plan
tags: [lifecycle]
---

# Implementation Plan — TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE

**Plan version 2, the last one.** Read on origin/main 19770e06f (inspected only, nothing run). Sources: rpg-implementer-2's draft, the designer ruling (appended at the end of this file), rpg-planner's three-PR ruling and changes.

## Summary
Every body gets an archetype id, in three PRs. For a recipe-built body the archetype is a **label and a help value only**: no stats, gear, gold, faction, traits or drives come from the row. That is enforced by a label-only flag, set per recipe, with an exit rule (below). The first design-fit run returned NOT REVIEWABLE with an advisory answer for the flag (design_fit_reply.md); it is not a pass, and this version is to be rerun.

Line numbers: `resolver` = `src/worldassembly/resolver.py`.

## Why naming the archetype on the recipe is not enough (PR 1 trap)
Once `PopulationSpec.archetype_id` is set, three places treat the row as the body's source:
- `resolver:1044-1088` builds the compile profile from the archetype: faction_id, role_id, traits, all profile ids, **starting_gold/items** (merchant: 250 gold, potions, rations, repair kit).
- `src/worldbuilding/compiler.py:182-186` applies that gold and those items.
- `src/worldassembly/entity_spawner.py:94` sends the body to `ArchetypeEntityFactory.build_entity` (campaign and `CatalogScenarioStateBuilder` path): stats, inventory, occupation, traits, cognition/drive/need profile ids all come from the row.

So a recipe-named archetype must be marked **label only**.

## Every reader of archetype_id in src (grep of `archetype_id|.archetype_id|"archetype_id"`)
"Change" = what differs for the heroes and merchants once they carry an id, with the label-only flag.

Counts in the committed resolved worlds (yaml read): 35 archetype-less entries.
- Daily-run worlds: 15 heroes and 15 merchants.
- All shipped worlds: **51 bodies**: 30 heroes (3 in each of 10 worlds, urban_political among them; the other 5 of the 10 are test and routing worlds), 15 merchants in 4 worlds (frontier_extended 3, frontier_living_world 3, swamp_border_world 3, urban_political 6), 6 bandit scouts in 1 world (dungeon_crawl).

The designer ruling's "15 heroes" is the daily-run figure, so the two do not contradict; its "3 in each of 5 worlds" and "the 30 bodies" do not cover all shipped worlds. The before/after body diff and the identity tests cover all 51, and the PR body discloses per world.

| Reader | Change |
|---|---|
| `src/engine/danger_reports.py:273` `_defend_weight` | **Behaviour**: hero 0 -> 0.8, merchant 0 -> 0.1. Intended. |
| `src/entities/archetype_factory.py:88` `declared_newborn_role` | Role stays CITIZEN; source NO_ARCHETYPE_DEFAULT -> ARCHETYPE (births spy/event field). |
| `src/entities/archetype_factory.py:259` `_newborn_properties` | None: writes the species' newborn archetype, not the mother's. |
| `src/world/births.py:159` | None (species.newborn_archetype). |
| `src/entities/identity_resolver.py:92,108` | Fills `.archetype_id`; only consumer is quests.py:75. body_verdicts and faction.py read faction only. |
| `src/engine/quests.py:75,96-106` | None today: nothing in src or content writes `target_archetype_id`. |
| `src/worldbuilding/compiler.py:171-172` | Stamps the property: canonical/state hashes change. |
| `src/worldbuilding/compiler.py:795` | Archetype-less MONSTER-breeder refusal skipped; these are not MONSTERs. |
| `src/worldassembly/entity_spawner.py:94,112` | **Would change stats/items/role/traits**: stopped by the label-only flag (step 2). |
| `src/worldassembly/entity_spawner.py:152` legacy guard | Stamps the property already; with the flag nothing else differs. |
| `src/worldassembly/resolver.py:403-460` (v2 module populations) | None: v1 recipes do not go through it. |
| `src/worldassembly/resolver.py:900-907` | None: v2 writer. |
| `src/worldassembly/resolver.py:1039-1070` | **Would change faction, traits, gold, items**: step 2 keeps the recipe branch. |
| `src/worldbuilding/reachability.py:34-36` | Heroes/merchants now add their role's compatible_traits: fewer WORLD-REACH-001 issues; validation_report.json and the baseline fixture change. No runtime body change. |
| `src/worldbuilding/diet_declaration.py:21` | None (error text). |
| `src/worldgeneration/generator.py:72-77,275,293` | Catalog reader: a town_council "hero" request now picks town_hero; the fallback (frontier_guard, first by id) is unchanged. |
| `src/content/repository.py:240-245` | town_hero must declare newborn_role. |
| `src/content/repository.py:293-300`, `:271` | None (species/risen rows). |
| `src/content/resolver.py:416-582`, `validator.py:391-494,552,772`, `schema.py:438`, `reference_graph.py:98`, `src/core/registries.py:517`, `contract_builder.py:37`, `runtime_contract.py:23`, `archetype_factory.py:42,113,257`, `worldassembly/models.py:46`, `worldbuilding/schema.py:211` | None: content resolution, validation, declarations, writers. |
| `src/domains/campaigns/state.py:129` / `orchestrator.py:554` | Carries the property across episodes. |

Not read from the archetype by id: sight (species sense profile), diet (species), tuning rows, traits, drives, adventure routing (`cognition_profile_id`, not stamped in label-only mode). Help values = `defend_weight` only.

**Hero row: `town_hero`, not `adventurer_hero`.** Readers do take faction, stats and relations from a row (`resolver:1044-1088`, `entity_spawner:94-119`), and adventurer_hero is hero_guild.

## The label-only flag

**The flag.** A recipe field `PopulationRecipeSpec.archetype_label_only`, carried to `ResolvedEntityProfile.archetype_label_only` (PR 1, steps 1 and 2). PR 1 sets it on the five recipes it names. The classic compile and the spawner then build the body from the recipe and take only the id from the row. It is all-or-nothing: **naming goods or gear on a row does not reach a flagged body.**

**Exit rule.** A population loses the flag when its row describes the body truly (goods, gear, stats) on both build paths. Losing it is deleting the recipe's `archetype_label_only` line; the body then takes the whole row, so the row's traits and profiles apply too and that ticket must make them true or get the designer's ruling on the change. Worn gear is not behind the flag.

| Population (recipes) | Loses the flag with | How its part is delivered |
|---|---|---|
| Merchants (trading_company_hub, 1) | TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN | Removes the flag, so the row's `merchant_trade_pack` applies on both paths. Traits and profiles come with it (`trade_pragmatist` has `supports_adventure_routing: true`); that ticket settles this. |
| Heroes (hero_adventurers, 3) | TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED | The gear is declared on the row and read by both build paths (no build path sets equipment slots today), and the flag is removed in the same change. `town_hero` stats already equal the role default. |
| Bandit scouts (scalable_bandit_camp, 1) | TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED for gear | Stats differ (`bandit_scout_base` on the row, `goblin_scout_base` today): the stats part waits for TCK-20261001-SPAWN-AND-DERIVATION-HOLD-INCOMPATIBLE-DERIVED-STAT-MODELS. Until then the scouts stay flagged, and get their gear when they lose the flag. |

The stats part of the rule waits for TCK-20261001-SPAWN-AND-DERIVATION-HOLD-INCOMPATIBLE-DERIVED-STAT-MODELS wherever a row's stats differ from today's body.

**Removal of the flag itself.** When the last flagged population is gone, the ticket that removes it also deletes both `archetype_label_only` fields, the list test and the recipe builder. By the table that is the last of the three tickets above to land.

**Guard.** PR 1 adds a test that lists the flagged populations (module id and recipe index, five entries). The list may only shrink: a flagged recipe that is not listed fails.

**Alternative: no flag, ordinary field overrides.** The recipe names the archetype; world data overrides single parts by ordinary fields (inventory none, etc.); `town_hero` is written to equal today's hero.

Can it keep the recipe-built bodies identical? As far as reading answers:

- **Classic compile (`WorldCompiler.compile`): yes, with new code for one override.** Stats come from `_resolve_entity_stats` in both profile branches (`resolver:1017`, `1124`), not from the row. The compiler applies no traits and stamps no profile ids (`compiler.py:757-848`). The row's faction must equal the recipe's. Only gold and items differ (`compiler.py:179-186`). The override has no working field today: `PopulationRecipeSpec.inventory_profile` exists (`recipe.py:104`) but is carried as `inventory_seed`, which nothing reads. It would have to replace the row's `starting_gold`/`starting_items` in `resolver:1084-1085`. No shipped module or world.yaml sets it. A `town_hero` row that names an empty pack needs no override; merchants need one until TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN; the scouts need one (`goblin_looter_pouch`: 5 gold, a token) or their own row.
- **Spawner path (`WorldEntitySpawner`, native build): no, not by ordinary fields alone.**
  - Stats come from the row (`contract_builder.py`), not the profile. `town_hero` can name `hero_base` (the role default; `adventurer_hero` has `frontier_guard_base`) and merchant rows already equal the role default. `bandit_scout_base` is not the scout role default `goblin_scout_base`.
  - Traits are the row's plus the species' `natural_traits` (`content/resolver.py:507`); today's body has none, and no recipe field removes them.
  - `cognition_profile`, `drive_profile` are required on a row (`content/schema.py:417-418`), and the factory stamps cognition, drive, need, skill ids and `spawn_region` as properties (`archetype_factory.py:111-131`). No "none" exists. `trade_pragmatist` has `supports_adventure_routing: true`, so an override-free merchant would become eligible for adventure routing on this path; today it is not.
  - Home position: no difference (human `home_range: none`).

So identity on both paths needs, beyond data: the inventory override read, and on the spawner path either new "none" handling for traits and profiles (close to the flag, spread over several fields) or an accepted body change there, which the ruling's principle (no new drives) does not allow without the designer.

**Which leaves fewer paths.** With the flag: three body builds remain after PR 3 (native, recipe builder, classic compile). With the alternative: two (native, classic), but only once the spawner-path differences are resolved, which no listed ticket does.

**Decision for PR 1: the flag**, with the exit rule above (the design-fit reply's advisory answer agrees; it carried no verdict).

## Durable fields: key and lifecycle

Key of all of them: the population id (`PopulationSpec.id`, the key of `CompileContext.entities` and of `population_recipes`).

| Field | Set | Fixed | Read | Removed |
|---|---|---|---|---|
| `PopulationRecipeSpec.archetype_id: Optional[str]` | world module yaml | module load | recipe merge in the resolver (copied to `PopulationSpec.archetype_id`) | stays |
| `PopulationRecipeSpec.archetype_label_only: bool = False` | world module yaml, beside `archetype_id` | module load | `CompileProfileResolver.resolve` | per population by the exit rule; the field with the last one |
| `ResolvedEntityProfile.archetype_label_only: bool = False` | `CompileProfileResolver.resolve`, from the recipe | resolve; written to compile_context.json only when True | `WorldEntitySpawner` at spawn | with the last flagged population |
| `identity.properties["archetype_id"]` (existing key, newly filled for these bodies) | body creation: compiler or spawner | creation, never rewritten | the readers in the table above | stays; typed by TCK-20261127-ARCHETYPE-AND-POPULATION-ARE-TYPED-IDENTITY-FIELDS |

`archetype_id` names the same row everywhere; on a flagged recipe only the id (and what readers look up by it) applies to the body. Say this in the field description.

## Seam list

Added functions or seams called from outside their module.

| PR | Seam | Signature | Called from |
|---|---|---|---|
| 1 | new `src/worldassembly/label_archetype.py` | `require_recipe_archetype_matches(catalog_repo: CatalogRepository, population_id: str, recipe: PopulationRecipeSpec) -> None` (raises `ResolverError`; no-op without `archetype_id`) | `resolver.py`, v1 recipe merge |
| 1 | recipe fields (data seam) | `PopulationRecipeSpec.archetype_id: Optional[str] = None`, `.archetype_label_only: bool = False` | module yaml, `resolver.py` |
| 1 | profile field | `ResolvedEntityProfile.archetype_label_only: bool = False` | written in `resolver.py`, read in `entity_spawner.py` |
| 2 | new `src/content/kind_archetype.py` | `archetype_id_for_new_body(catalog: CatalogRepository, species_id: str, parent: Optional[EntityState] = None) -> str` (parent's id, else the species' `newborn_archetype`, else a typed refusal naming the kind) | `systems/world_systems/generator.py`, `world/boss.py`, calamity and territory spawns |
| 3 | none added | refusals and deletions only | - |

No signature of an existing function changes. A validator on `PopulationRecipeSpec` refuses `archetype_label_only` without `archetype_id` (inside its module).

# PR 1 — recipes name an archetype; heroes and merchants (and the bandit scouts)
Child ticket: TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE. PR 2 has its own child; this ticket closes with PR 3.

### Step 0 — ticket
Widen Scope to `spawn_*` and the no-context compile; record the three-PR split. TCK-20261127-ARCHETYPE-AND-POPULATION-ARE-TYPED-IDENTITY-FIELDS stays open and follows.

### Step 1 — data and schema
**Gate:** steps 1 and 2 start only after the design-fit rerun on this version.
**Files:** `data/content/entities/entity_archetypes.yaml`, `src/worldbuilding/recipe.py:86`, `data/content/world_modules/{hero_adventurers,trading_company_hub,scalable_bandit_camp}.yaml`
**Change:**
- New row `town_hero`: copy `adventurer_hero` (species human, role hero, newborn_role CITIZEN, `defend_weight: 0.8`, same profiles, traits, themes), `faction: town_council`. Comment: for recipe bodies only the id and defend_weight apply.
- `PopulationRecipeSpec.archetype_id: Optional[str] = None` and `archetype_label_only: bool = False` (model is `extra="forbid"`), with a validator refusing the flag without an id. `worldmodules/normalizer.py:146` passes recipe objects through.
- Name it on each of the five recipes, each with `archetype_label_only: true`: hero_adventurers x3 `town_hero`; trading_company_hub `traveling_merchant`; scalable_bandit_camp `bandit_scout` (bandit_company, scout, no defend_weight; 6 bodies in dungeon_crawl; they take the label and are listed in the PR body diff).
- Comment on the merchant recipe: "starts empty: the row's merchant_trade_pack is not applied; ends with TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN" (that ticket is filed on rpg-planner's branch, not yet on main; weapons and armour are not its subject, they are TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED). Do not edit `traveling_merchant`.
**Do NOT touch:** species_id lines (stay), stat profiles, counts, `traveling_merchant`, `adventurer_hero`.
**Verify:** content load and validation tests.

### Step 2 — label-only resolution
**Files:** `src/worldassembly/resolver.py`, `src/worldassembly/label_archetype.py` (new), `src/worldassembly/context.py`, `src/worldassembly/entity_spawner.py`
**Change:**
- `resolver:~475` (v1 recipe merge): when `pop.archetype_id` is set, require the row to exist with the same faction, role and species as the recipe, else raise `ResolverError` naming population and archetype; pass `archetype_id=pop.archetype_id` to `PopulationSpec`. The check is `require_recipe_archetype_matches` (seam list; file size/complexity gate).
- `ResolvedEntityProfile.archetype_label_only: bool = False`. In `_empty_entity_purse` / `to_dict` (context.py) omit it when False, so other worlds' compile_context.json do not churn.
- `CompileProfileResolver.resolve` (`resolver:1006-1104`): `label_only = bool(getattr(pop_recipe, "archetype_label_only", False))`. When True take the **else** branch (recipe-built profile), adding only `archetype_id` and `archetype_label_only=True`. Recipes synthesized for v2 populations (`resolver:419`) do not set the flag, so they keep the archetype branch.
- `entity_spawner.py:94`: native path only when `profile.archetype_id and not profile.archetype_label_only`; otherwise `_spawn_legacy_guard` (already stamps the id at :152). Update the docstrings at :21-23, :46-47.
**Do NOT touch:** `_resolve_entity_stats`, `_with_declared_inventory`, factory, compiler.
**Verify:** new unit tests: (a) label-only profile equals the archetype-less profile field for field except the two new ones; (b) spawner path body equals before except `properties["archetype_id"]`; (c) mismatched faction/role/species and unknown id refused; (d) new `tests/unit/worldassembly/test_label_only_populations_may_only_shrink.py`: the flagged recipes in `data/content/world_modules/` are a subset of the five listed.

### Step 3 — regenerate resolved worlds
**Change:** `make world-resolve WORLD=<id>` for: crowded_frontier, urban_political, frontier_marches, lifecycle_full_coverage_world, hero_guild_routing, simq_routing_test, unit_information_density, unit_information_routing_pilot, unit_information_source, unit_selfmodel_pilot, frontier_living_world, frontier_extended, swamp_border_world, dungeon_crawl. Then update `tests/fixtures/world_grammar_reachability_baseline.json` (removals only; any addition is a stop).
**Verify:** `tests/integration/worldassembly/test_resolved_snapshot_freshness.py`, `tests/unit/worldbuilding/test_corpus_reachability_baseline.py`. Put a field diff in the PR body: resolved yaml gains only `archetype_id`; compile_context gains only `archetype_id` and the flag (provenance fingerprints aside). Compile each world before and after and diff every body, all 51 included: only `properties.archetype_id` differs (stats, gold, items, faction, traits, occupation equal).

### Step 4 — tests that assumed no archetype
`tests/unit/worldassembly/test_archetype_less_bodies_take_the_population_role_as_occupation.py`: asserts no archetype_id on these modules. Keep the occupation/routing checks and the no-cognition_profile_id check; assert the id is `traveling_merchant` / `town_hero`. Then grep tests naming the changed modules and worlds and run them (`test_identity_defaults_unchanged_at_t0`, `test_assembly`, `test_corpus_diversity`, `test_hero_guild_routing_population_stability`, campaign spawn wiring, hash pins).

### Step 5 — scenarios with control
**Files:** new `tests/mechanic_scenarios/test_a_hero_answers_an_attack_and_a_merchant_does_not.py` (shared runner; bodies from a classic compile of a shipped world, not hand-built).
**Change:** (a) a hero near a townsman under attack sets out; control: same setup with archetype_id removed, the hero does not; (b) a merchant in the same place does not set out; control shows the setup does produce a report the merchant holds.
**Verify:** these plus `test_a_newborn_answers_for_its_own.py`.

### Step 6 — docs and disclosure
`docs/world/assembly_contract.md` entity spawner section: label-only archetypes. **No divergence entry and no SimQ anchor sample in this PR** (both are done per milestone, #1093 8024911069); the PR body discloses instead: which heroes now go to attacks they hear of, per world; more hero deaths and fewer town deaths are both possible; merchants start empty as before; the body diff, bandit scouts listed. The merge ask says the behaviour change. **Not on main the same day as the help values** (not in one daily run with them).

# PR 2 — live paths stamp the id (short)
Child ticket: TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID. Open for its own plan: how data names the boss and calamity rows without an id string in src.
Sites: `src/systems/world_systems/generator.py:139-225` (spawn_hero, spawn_monster, spawn_magical_demonic_entity, spawn_goblin), `src/world/boss.py`, calamity spawn; `certification/`, `testing/`, `perf/` builders call the same data only where they use spawn_*. Rule (designer 4): a body copied from a parent takes the parent's archetype; a fresh one takes the kind's newborn_archetype; neither: refused with the kind named. World boss and calamity creature get own rows in data at 0.0 with today's profiles; no id strings in src. Stamp id only: no factory, no stat change (that stays with TCK-20261001-SPAWN-AND-DERIVATION-...). Tests: lair, boss, territory spawns carry an id; a territory mob's newborn role is reported (CITIZEN -> MONSTER where the row says so).
Does **not** close TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN: that needs a typed community membership; the goblin archer/scout grandchild flip remains.

# PR 3 — error where the world makes a body; deletions (short)
Recipe/compile without an archetype and spawn without one raise; delete `_spawn_legacy_guard` and the breeder refusal (`compiler.py:795`, `content/archetype_less_breeders.py`). The label-only branch must first get its own builder home (it uses the legacy guard after PR 1), so if the label-only flag wins, "delete the legacy guard" means renaming it to the recipe builder (accepted by rpg-planner). If the alternative wins, it is deleted outright. No-context compile errors last, after its tests move (TCK-20261020). Hand-built V2EntityBuilder fixtures not covered.

## Scope Guards
No newborn_role changes; no stat, gear, gold, faction or drive change in PR 1; no typed identity fields; no help-value edits to other rows.

## Dependency Map
1 -> 2 -> 3 -> 4/5 -> 6. PR 2 after PR 1; PR 3 after PR 2.

## Acceptance Criteria Map
| AC | Step | Test |
|---|---|---|
| No shipped population spawns without an archetype | 1-3 (populations); PR 2 (live spawns) | step 3 body diff; PR 2 spawn tests |
| legacy_no_archetype = 0 in the births spy | 1-3 | births spy on the regenerated worlds (needs a host slot) |
| No living body lacks an archetype after births, lair, boss, territory spawns | PR 2 | PR 2 spawn tests |
| Recipe-built bodies unchanged in stats, gold, items, faction, traits | 2-3 | step 2 unit tests, step 3 body diff |
| A hero sets out, a merchant does not | 1-2, 5 | step 5 scenarios |
| No parent archetype and no kind default: refused, kind named | PR 3 | PR 3 refusal tests |

## Anti-Drift Notes
Never let a recipe-named row reach `_with_declared_inventory` or the factory. Legacy guard uses `profile.traits`: keep the recipe branch so it stays empty.

## Unresolved Questions
1. The design-fit rerun on this version has not happened.
2. PR 2 only: how data names the world boss and calamity rows (PR 2 section).

## Designer ruling (copied from drafts)

Kept as written. Its counts are read with the reader section's: 15 heroes is the daily-run figure; all shipped worlds hold 30 heroes and 51 bodies in total.

### rpg-designer, 2026-12-26: every body has an archetype (read on main, nothing run)

Principle: here the archetype is a label and a help value. It hands no body new stats, gear, gold, faction or drives.

1. Heroes: help value 0.8, as adventurer_hero has. They answer for their own side (town_council and those it trusts), wherever they stand; no "town I stand in" rule.
   adventurer_hero belongs to hero_guild and these 15 to town_council; the body keeps town_council. If any reader takes faction, stats or relations from the archetype for a living body, use a row of its own, "town_hero" (same values, faction town_council, 0.8). The plan names the readers it checked.
   Merge ask: with the owner's 0.8 a hero now goes to attacks it hears of; before, it did not.
2. Travelling merchants: traveling_merchant, 0.1, today's empty start. Put "starts empty" where the world data sets the merchant down, not in the archetype's own pack; name the role-gear ticket beside it, so the exception ends.
3. World boss and calamity creature: one archetype each, 0.0, with today's profiles. Whether others help them depends on the helpers' values.
4. Copies: a body copied from a parent takes the parent's archetype; a body made fresh from its kind takes the kind's newborn_archetype; neither exists: refused at load or creation with the kind named, never a silent 0.

Tests: no living body without an archetype at start, after births, after lair, boss and territory spawns; stats, gold, items and faction of the 30 bodies the same before and after; a hero near a townsman under attack sets out; a merchant does not.
Disclose: 15 more fighters who come to help, 3 in each of 5 worlds; more hero deaths and fewer town deaths are both possible. Not in one daily run with the help values of the other kinds, if the order allows.

## Deviations (PR 1)
- Step 2: no `label_only` local; the condition reads the recipe inline, and the recipe-built branch sets `archetype_label_only=bool(archetype_id)` (only a label-only id reaches it). `resolver.py` was at its ceilings, so `label_archetype.py` became `recipe_checks.py` (all of a recipe's content checks) and per-individual placement moved to `spawn_position.resolve_spawn_positions`.
- Step 3: not run by the implementer (it needs `src` imported). `archetype_pr1_kit_v1.sh` regenerates and writes `regen.patch`.
- The exit-rule table still says the scouts get their gear when they lose the flag; rpg-planner's later ruling (worn gear is not behind the flag) overrides that.
- Review: a sixth flagged recipe, `standard_villagers` recipe 0 (`data/world_modules/populations/`, a test module), is in the may-only-shrink list; the exit table does not list it. The flag's fields cannot be deleted before it loses the flag.
