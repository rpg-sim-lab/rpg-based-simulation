---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL
artifact_type: investigation
tags: [faction, economy, social, world]
---

# Investigation: a town is held by its own council (8d)

Read on 2026-12-22 at d808dfdd7 (main 5f9962387 plus the ticket). By grep, reading and two scripts that only parse the committed yaml/json. No world was compiled, no test or probe was run. Every table is a static emulation until the compiled check runs in a host gap.

## 1. The ruled t0 amounts do not match the committed worlds

The ticket (and the ruling built on it) says the gate worlds start with 3,000 in the purse towns spend. By reading, they start with **1,000**.

- `_compile_factions` (`src/worldbuilding/compiler.py:372-396`) calls `get_faction_enum(id, context=context)`. It uses the catalog bucket only for ids in `context.legacy_factions`. For any other id it guesses from words in the name.
- `context.legacy_factions` is filled only from factions that have a **population** (`src/worldassembly/resolver.py:962-971`). The committed `resolved/compile_context.json` files show the same.
- All 17 catalog factions are declared in every world, so each world holds 17,000 in treasuries. But `forest_wardens` and `dwarven_mine_clan` contain none of the guessed words. With no population they land in NEUTRAL, not HERO_GUILD.
- `dwarven_mine_clan` has a population in no world. `forest_wardens` has one in two: `frontier_extended` and `simq_scale_stress_seed42`.
- Independent support: `TCK-20261009-FACTION-TREASURY-IS-ONE-TYPED-ACCOUNT-EXCH-02-C`, `probes/paired_table_main_vs_batch3.txt:125`, recorded the hero treasury at 985 after three 5-gold top-ups, in 15 runs over urban_political, frontier_living_world and crowded_frontier. That is a start of 1,000.

The rule itself still holds: the owner's purse at head must equal BASE's. Only the number changes.

The name guess puts the coin of unpopulated factions in the wrong bucket (up to 10 factions per world). That is an existing defect. Fixing it here would change purses, which the rule forbids, so it needs its own ticket (rpg-planner's call).

### t0 table, every world

"Head" is the plan's option A (wardens and dwarves bucketed TOWN_COUNCIL). Treasuries only: entity, building and ground coin do not depend on the faction of a body by reading, and the compiled check must confirm it with `total_coin`.

| world | town regions owned | BASE owner purse (HERO_GUILD) | head owner purse (council) | BASE council purse (idle) | head hero_guild purse (idle) | all treasuries BASE = head |
|---|---|---|---|---|---|---|
| camp_maturity_calibration_pilot | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| crowded_frontier | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| dungeon_crawl | none | no owner (1,000 in the bucket) | no owner (1,000 in the bucket) | 1,000 | 1,000 | 17,000 |
| frontier_extended | hometown, trading_hometown | 2,000 | 2,000 | 1,000 | 1,000 | 17,000 |
| frontier_living_world | hometown, trading_hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| frontier_marches | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| generated_frontier_3_42 | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| hero_guild_routing | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| highland_traverse | none | no owner (1,000 in the bucket) | no owner (1,000 in the bucket) | 1,000 | 1,000 | 17,000 |
| lifecycle_full_coverage_world | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| mechanic_scenario_combat_judgement_withdrawal | none | no owner (1,000 in the bucket) | no owner (1,000 in the bucket) | 1,000 | 1,000 | 17,000 |
| quest_dense_frontier | none | no owner (1,000 in the bucket) | no owner (1,000 in the bucket) | 1,000 | 1,000 | 17,000 |
| resource_dense_basin | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| sandbox_world | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| simq_routing_test | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| simq_scale_stress_seed42 | hometown | 2,000 | 2,000 | 1,000 | 1,000 | 17,000 |
| swamp_border_world | hometown, trading_hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| unit_faction_tension | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| unit_information_density | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| unit_information_routing_pilot | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| unit_information_source | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| unit_selfmodel_pilot | hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| urban_political | hometown, trading_hometown | 1,000 | 1,000 | 1,000 | 1,000 | 17,000 |
| wilderness_survival | none | no owner (1,000 in the bucket) | no owner (1,000 in the bucket) | 1,000 | 1,000 | 17,000 |

No world makes the ruling impossible. In 17 of the 19 worlds with an owned town, the council's own 1,000 already equals BASE's 1,000, so the key change alone meets it. The other two need the wardens' 1,000 to move with the towns. `highland_traverse`'s hometown is type `settlement`, so it has no owner today and keeps none.

## 2. serves(), every faction

Subject against the town owner (no context, as `serves()` calls it). Only bodies whose species keeps coin are served at all.

| subject faction | old: hero_guild | new: town_council | changed |
|---|---|---|---|
| hero_guild | served | served | no |
| town_council | served | served | no |
| neutral | served | served | no |
| wild_beast_pack | not hostile (keeps no coin) | not hostile (keeps no coin) | no |
| goblin_warband | refused | refused | no |
| merchant_league | served | served | no |
| bandit_company | refused | refused | no |
| forest_wardens | served | served | no |
| **orc_clan** | **served** | **refused** | **yes** |
| dwarven_mine_clan | served | served | no |
| moon_cult | refused | refused | no |
| undead_remnants | refused | refused | no |
| arcane_circle | served | served | no |
| swamp_tribe | served | served | no |
| dragon_cult | refused | refused | no |

(Correction 2026-12-23: only the sale to a shop and the paid shift ask `serves()`; meals, beds and repairs do not, TCK-20261109-M1-WHO-A-PLACE-REFUSES.)
| spirit_court | not hostile (keeps no coin) | not hostile (keeps no coin) | no |
| wild_fauna | not hostile (keeps no coin) | not hostile (keeps no coin) | no |

`orc_clan` has no perspective and no row toward hero_guild, so `is_hostile` answered: alignment `rival` is not `invader`, not hostile. It has a row toward town_council (`orc_clan_to_town`, hostility high). So orcs lose trade, meals, beds and paid work in towns. Seven worlds hold orcs and an owned town: crowded_frontier (a gate world), frontier_marches, frontier_extended, generated_frontier_3_42, lifecycle_full_coverage_world, resource_dense_basin, simq_scale_stress_seed42.

## 3. The trio's relations change when they join the council

`hero_guild` has a perspective; `town_council` has none. So the trio stops being judged by perspective labels and is judged by rows, then by the legacy fallback. Human trio, relation rows re-keyed as the ticket says:

| other faction | change |
|---|---|
| **orc_clan** | orc toward trio: not hostile -> **hostile**, at any distance. Trio toward orc: a contextual threat -> **hostile at any distance**. Today the trio may already choose to fight an orc it perceives within 10 tiles, because goal scoring counts a contextual threat as hostile there (the tactical layer: engaged, or within 5 tiles). |
| swamp_tribe | trio toward lizardfolk when engaged: hostile -> not hostile. The other direction is unchanged, and an attack stays legal when engaged. |
| arcane_circle, spirit_court, wild_fauna | no hostility, but an attack becomes legal: nothing is declared either way, so `_attack_permitted` compares buckets (`legality.py:239-240`). Townspeople are in this state today. |
| town_council | ally of another faction -> same faction. `are_entities_allied` is now true, so townspeople and trio count as each other's allies in the outnumbered check (`cognition.py:141`) and in grief at a death (`intake.py:46`); no faction sentiment arises between them. |
| the rest | no change |

**An orc-trio pair is a people-on-people pair that starts more readily than in BASE.** The ticket says such a pair stops the stage. It follows from an existing row, `orc_clan_to_town`, so it needs a ruling before the kit, not after. Gate world affected: crowded_frontier. The trio is not in frontier_living_world, and urban_political has no orcs.

**Swamp tribe: the trio stops fighting back (a defect, answered 2026-12-22 by reading, line numbers rechecked at a166462ad; nothing run).** Attacked by a lizardfolk, a council body neither fights nor flees:
- `town_council` has no perspective and no row toward `swamp_tribe`, so `is_hostile_compat` falls back to `is_hostile` (`faction.py:223-227`): defender against rival, not hostile. The species row is never read.
- `hostility.relation` (`hostility.py:41-46`) returns NONE: not faction hostile, and neither may eat the other. A recent hit does not change it.
- Fight: `tactical.py:306,347` has no hostile; `CombatEngageScorer` (`scorers.py:228`) scores 0; the recent-hit case in `engagement_candidates.py:43` is for wild creatures only.
- Flee: `tactical.py:272` sees no threat; `:333` has nothing to avoid. No opportunity attack (`legality.py:466,537`).
- Legality permits the hit back. AGENCY-07's amendment "when to fight back" is not met.
- Every council body is already in this state in BASE (frontier_marches, simq_scale_stress_seed42, swamp_border_world). The trio meets the tribe only in frontier_marches.
- Proposed fix: a row `town_to_swamp_tribe`, hostility `medium_contextual`. It gives the trio its BASE verdict (tactics: hostile when engaged or within 5 tiles), and townspeople gain it too. **Goal scoring is wider:** `CombatEngageScorer` always passes `combat_engaged=True`, so any contextual row counts as hostile there at up to 10 tiles (`ENTITY_TARGET_PERCEPTION_RADIUS`), before any hit. That is existing behaviour (the trio toward the tribe, townspeople toward beasts), now also townspeople toward the tribe. Ruled 2026-12-22: the row stands and the range is disclosed; `TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT` is filed for the scorer.
- Other one-sided pairs in BASE, from the static table: merchant_league on orc_clan and goblin_warband, hero_guild on orc_clan, swamp_tribe on arcane_circle, goblins and undead on the two cults. Not this ticket.

**Company count, new with #1203** (`power_judgement.py`, `_reads_alike`): a body near the other one counts as its company when it shares its faction or species and reads the same to the observer. An orc now rates trio and townspeople alike as hostile, so an orc judges a trio member or a townsperson one band stronger when at least two such companions stand within 4 tiles of it (`company_min_bodies` 2, `company_radius_tiles` 4, `power_settings.yaml`). At BASE trio and townspeople did not count for each other, because the trio was not hostile to the orc. The lizardfolk row changes no count: both bodies are read at one distance, not engaged.

Council and wardens: today neither declares the other and their buckets differ, so an attack between them is legal. The re-keyed rows declare them friendly, so it becomes illegal.

## 4. Readers of the legacy bucket (plan question 1)

What changes if `forest_wardens` and `dwarven_mine_clan` move from HERO_GUILD to TOWN_COUNCIL:

| reader | effect |
|---|---|
| `compiler._compile_factions` | the wanted effect: a populated wardens faction's 1,000 joins the council's purse |
| `legality._attack_permitted` fallback (`:239-240`) | **a decision reader.** Wardens-council: already declared by the re-keyed rows, so the bucket adds nothing. Dwarves-council: attack legal -> illegal. Dwarves-trio: stays illegal; without the re-bucket it would become legal. No world has a dwarf-clan body today. |
| `town_resolution.py:120` suppression | latent: no writer in `src/` turns suppression on |
| `environment.py:83` stronghold aura | dead (R3b removes it) |
| `faction.py` `get_alignment_bucket`, `is_hostile` | read the bucket only for ids missing from the catalog: no effect |
| `region_threat_classifier.py:162` | accepts both buckets; the class has no caller in `src/` |
| `place_tax.offering_faction_payer` | both `faction_source=` writers in `src/` pass None, so nobody is charged |
| campaign carry-forward (`orchestrator.py:592-612, :867`) | groups by the bucket number: these bodies move from `faction_0` to `faction_2` in alive status and social-memory keys |
| `archetype_factory`, `entity_spawner`, newborns (`mother.identity.faction`) | store the new number; no decision |
| state fingerprint, presenters, inspector, vitals, `semantic_entity_index.by_faction` | hash and display; the index has no caller outside its own module |
| `metrics.faction_power` | keyed by region owner, not by body |

Hostility, taboos, hazard immunity and personality read the catalog id in `properties["faction_id"]`, not the bucket.

## 5. Region owner

- Only `hometown` and `trading_hometown` are type `town` in any committed world. `runtime_regions.yaml` declares `hometown: town_council`. `trading_hometown` is a namespaced id with no entry, so it takes the default. Every town therefore resolves to `town_council`.
- **Liberation reaches places that are not towns.** `registries/mechanisms.yaml:2464` records `goblin_camp` going None -> HERO_GUILD at t1203 (frontier_living_world) and t1503 (frontier_marches).
- Using the declared owner for such a region would be wrong: goblin_camp declares goblin_warband, so it would be "liberated" back to the goblins.
- **A trap for later content:** the liberation test re-fires while influence >= 50 and the owner is not a protector (`world_dynamics.py:154`). Towns start at influence 100. A town whose declared owner is not `defender`-aligned would be re-taken every tick, with an event each time. No town declares one today (`settled_quarter_district` declares merchant_league, but it is not a town region).
- **A rival owner has the same problem as an invader.** `orc_clan` and `swamp_tribe` are stored as MONSTER_HORDE, which `influence.py` reads as an invader and clears. The code refuses them at build; ruling 5 allows rivals, so rpg-planner was asked.
- The current guard `new_owner != owner_fid` compares "HERO_GUILD" with a lower-case id, so it is always true.

## 6. SOVEREIGNTY_SHIFT readers

`event_shapers.py:1306` and `event_extractor.py:179` read the category, and the shaper copies the subject into a payload. `aggregators.py:32` groups events by (region, category, subject). `orchestrator.py:634` skips categories outside its significance map. **No reader compares the subject with "HERO_GUILD".** One test does: `tests/unit/world/test_sovereignty_events.py`.

## 7. Checkpoints and carry-over

By grep, `src/` has no loader that rebuilds an `AuthoritativeState` from a file: `checkpoint.py` computes digests. A campaign carry-over holds entities, factions, relations and narrative; nothing in `src/domains/campaigns` names `global_resources`. So no treasury coin can cross this change. A saved campaign survivor from the trio keeps `faction=0` and `faction_id=hero_guild`, which stays a valid faction until 8e.

## 8. Committed resolved files

- A composition world runs `resolved/world.resolved.yaml` with `resolved/compile_context.json`, never its `world.yaml` (`WorldRepository.load_world_with_context`). `region_ownership: {hometown: 0}` is stored there and **overrides** the compiler (`compiler.py:564`). A code change alone would change nothing in any committed world.
- All worlds with an owned town, a trio or wardens must be resolved again. `test_resolved_snapshot_freshness.py` compares `world.resolved.yaml` only, so a stale `compile_context.json` would pass unseen.
- **Pins that move beyond the owner and the key:** the trio is the only hero_guild population in 10 worlds, and each of them also has town_council bodies. `distinct_populated_factions` drops by 1 there: `world_compile_report.json`, `EXPECTED_DISTINCT_POPULATED_FACTIONS` (`tests/unit/worldassembly/test_corpus_diversity.py`) and the generated `config/simulation_quality/corpus_registry.yaml` (`faction_density`).

## 9. Other sites

- `src/perf/scenarios.py:427` and `src/perf/governance_scenarios.py:34` make HERO_GUILD the region owner. The key literals at `:448` and `:54` must move together with them, or upkeep would find an empty purse.
- `spawn_hero` has one caller, `src/certification/scenarios.py:52`.
- `campaigns/runner.py:66` and `scenario_runner.py:59` build bodies in a state with no region and no other faction, so their faction decides nothing there.

## 10. Compiled check (steps 0 and 7, 2026-12-22, host gap)

Seed 42, no kernel tick and no pytest. BASE is an unmodified export of a166462ad (`git archive`); head is this branch after `make world-resolve`.

- **BASE matches the t0 table in 24 of 24 worlds**: owned towns, HERO_GUILD purse, TOWN_COUNCIL purse, treasury total. The table states no `total_coin` and no NEUTRAL or MONSTER_HORDE split; those were recorded, not compared with it.
- **Head:** the council holds every owned town, the owner's purse equals the table in 24 of 24, `total_coin` and the number of bodies equal BASE in every world. Bodies moved: the trio in 10 worlds, 3 wardens' bucket in `frontier_extended` and `simq_scale_stress_seed42`. Five worlds compile to the same state as BASE (dungeon_crawl, highland_traverse, mechanic_scenario_combat_judgement_withdrawal, quest_dense_frontier, wilderness_survival).
- Against BASE regenerated by the same commands, the files differ only in owners, buckets, faction ids, `hero_guild` leaving the other perspectives, the dead-content warnings of the changed rows, `distinct_populated_factions` (-1 in the 10 worlds; `unit_information_routing_pilot` is not in the corpus registry, so 9 rows there), and hashes, ids and times.
- **Drift that was already on main and rides in these files:** regenerating unmodified a166462ad adds the trait `person` to 21 `compile_context.json` files and corrects a stale `state_hash` in 8 `world_compile_report.json` files. The compiled tick-0 state is identical with the committed and the regenerated content on BASE code in 24 of 24. No reader reaches it during ticks (by reading, rpg-planner-ubuntu and this seat): `WorldCompiler` never reads a profile's traits; the kernel gets only the path of the compile context; the `person` trait is read by `kind_facts` (`body_verdicts.py`), from the species catalog, and `is_person` reads the coin-and-trade trait, also from the catalog; the spawner that copies profile traits builds from the catalog at run time. The drift stays in this PR and the kit's BASE is not regenerated (rpg-planner-ubuntu, 2026-12-22).

## 11. The one regeneration after the final merge of main (2026-12-23)

Head 64d7c163a (main 1e60394da merged): all 24 worlds resolved, 22 compile reports, the corpus registry. Every field compared.

- **Committed 8d files against regenerated:** only fingerprints, `manifest_id`, `created_at`, `compile_duration_ms`, and the perspective text (`hero_guild` back in the `wild_beast_pack` list in 6 worlds and the `swamp_tribe` list in 2, as ruled). No state hash, population, position, owner, purse or `world.resolved.yaml` value moved, so 8a, R3b and #1241 change no compiled start state. The corpus registry did not change.
- **main's own drift** (plain 1e60394da regenerated in a scratch copy, against its committed files): the `person` trait in 21 compile contexts; `state_hash` in 8 reports and `canonical_state_hash` in 12; the order of three terrain warnings in 10 worlds; fingerprints.
- **8d only** (that copy against head): town owners to TOWN_COUNCIL, the trio's faction in 10 worlds, the wardens' bucket in 2, `hero_guild` gone from the goblin, merchant and undead perspectives, the unused-content warnings, `distinct_populated_factions`, and hashes and ids.
- **Correction of step 7:** it compiled every report with `--seed 42`, but main records highland_traverse at seed 91, resource_dense_basin at 602 and wilderness_survival at 101. Section 10 did not list that. The three are recompiled at main's seeds, so 8d changes no seed. No count field depended on it.

## Scripts

`/data/vboxuser/rpg3-8d/` on the ubuntu host: `t0_table.py`, `t0_md.py`, `hostility_tables.py`, and for section 10 `compiled_table.py`, `cmp_t0.py`, `semdiff.py`, `hashes.py`, and for section 11 `regen.sh`, `regen_base.sh` (local, not committed).
