---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL
artifact_type: plan
tags: [faction, economy, social, world]
---

# Plan: a town is held by its own council (8d)

Evidence and tables: `investigation.md` in this folder. Approved with changes by rpg-planner on 2026-12-22 (739ddd775).

## Rulings (2026-12-22)

- 1: 1,000 accepted; the t0 table replaces 3,000 / 4,000. A compile that differs from the table is a stop.
- 2: option A, accepted by the owner (#1093 comment 7942190282). The PR body discloses both changes and the lost food source. An effect in a gate world other than crowded_frontier, or another people-on-people pair, is a stop.
- 3: only `distinct_populated_factions` -1 in the 10 named worlds.
- 4: separate ticket, filed in this PR.
- 5: a neutral town owner is allowed and liberation skips a region its own holder has. An invader owner fails the build. A rival owner stored as MONSTER_HORDE (orc_clan, swamp_tribe) is refused too, ruled 2026-12-22: a storage limit until M2's typed owner, not a world rule.
- Swamp tribe: a defect; the fix is the row `town_to_swamp_tribe` in step 6 (investigation section 3), accepted 2026-12-22 with a required test.

## The questions as they were asked

1. **The t0 number.** The gate worlds' town purse is 1,000 at BASE, not 3,000 (investigation section 1). Recommended: keep the rule "head owner purse = BASE owner purse, world by world" and replace "3,000 / 4,000" in the ticket with the t0 table. The compiled check confirms the table before any edit.
2. **Orcs.** Two effects follow from the existing row `orc_clan_to_town` (hostility high):
   - towns stop serving and hiring orcs; (Correction 2026-12-23: only the sale to a shop and the paid shift ask `serves()`; meals, beds and repairs do not, TCK-20261109-M1-WHO-A-PLACE-REFUSES.)
   - orcs and the trio become hostile at any distance.
   - **(A, recommended)** accept both as what "the trio belongs to the council" means: orcs already treat the town's people this way. Disclose them, and have the kit count orc-trio pairs as expected.
   - (B) soften the orc-town rows. This changes how orcs treat every townsperson, so it is a gameplay change.
   - (C) keep the trio in hero_guild until 8e. The orc-trio change waits, but orcs still lose service, because that follows from the owner.
3. **Pins outside the ticket's fixture limit.** `distinct_populated_factions` drops by 1 in 10 worlds. Recommended: allow these pin moves; they follow directly from scope point 4.
4. **The name guess in `_compile_factions`.** Recommended: a separate ticket, because fixing it moves coin.

## The seven questions

1. **How the wardens' and dwarves' coin reaches the council.** Set `legacy_engine_bucket: TOWN_COUNCIL` for both in `factions.yaml` (option A). Readers and effects: investigation section 4.
   - One reader decides something: the attack-legality fallback. It makes a council-dwarf attack illegal and keeps a trio-dwarf attack illegal. No dwarf-clan body exists in any world. For wardens the re-keyed rows already decide.
   - **Alternative, option B:** leave the buckets, and give `FactionDefinition` an optional `treasury_bucket` that only `_compile_factions` reads. No body changes, but it adds a schema field that M2's typed treasury would remove, and trio-dwarf attacks would become legal.
   - Recommended: A. The dwarves change no t0 amount today; they move so the first world that populates them follows the same rule.
2. **A region with no town, when liberated:** the default council, `town_council`. It keeps today's behaviour (one liberator holds everything) under the new name. Not its declared owner: that would hand goblin_camp back to the goblins. This happens in real runs.
3. **`campaigns/runner.py:66` and `scenario_runner.py:59`:** list for 8e. Their states have no region and no second faction, so moving them decides nothing and would move fixtures this ticket excludes.
4. **Old key in a checkpoint or carry-over:** nothing in `src/` loads either one with treasury coin. No migration.
5. **SOVEREIGNTY_SHIFT subject:** no reader compares it. It becomes the new owner's enum name, `TOWN_COUNCIL`, in the same format.
6. **`treasury.py` docstring:** rewritten. Towns are held by TOWN_COUNCIL; the hero guild's bucket holds idle coin until 8e; the four-bucket debt stays M2's.
7. **Committed `resolved/` files:** regenerated, and this is required: the stored `region_ownership` overrides the compiler. Pins that move: investigation section 8.

## Steps

0. **Host gap, before any edit (BASE).** BASE is an unmodified checkout of a166462ad, the main sha merged on 2026-12-22 (rpg-planner-ubuntu). Compile all 24 worlds and record every treasury key and `total_coin`. If any row differs from the t0 table, stop and report.
1. **One place that names a town's owner.**
   - `data/content/defaults.yaml` gets `default_town_owner: "town_council"`; `DefaultCompileProfile` gets the field, required to name a catalog faction.
   - `FactionSemanticsService.region_holder(region_id, is_town)` returns the declared `controlling_faction` for a town region that has one, else the default. Its bucket comes from `get_legacy_faction_bucket`.
   - It raises for a town whose owner reads as an invader once stored as its bucket.
   - Liberation skips a region its own holder already has, so a merchant-held town is not re-taken every tick.
2. **Build.** `resolver.py:976` and `compiler.py:563` call it. Other regions still start with no owner.
3. **Liberation.** `world_dynamics.py:155-156` calls it. The event subject comes from the owner chosen. The MONSTER_HORDE branch (`:158-161`) and `influence.py:63` are not touched.
4. **Bodies.** The three recipes and the `factions:` list in `hero_adventurers.yaml`, and `spawn_hero`, take `town_council`. Occupation `hero` stays. The module description stops naming the hero_guild faction.
5. **Coin.** Buckets as in question 1. `treasury.py` docstring. In the two perf files, the region owner and the key literal move together.
6. **Rows.** Drop hero_guild_to_goblin, goblin_to_hero_guild, merchants_to_hero_guild, hero_guild_to_merchants, hero_to_town and town_to_hero. Re-key the two forest_wardens rows to town_council with the same axes. Drop hero_guild from the five group lists. Keep `hero_guild_perspective` (8e).
7. **Regenerate.** `make world-resolve` for the affected worlds, then the compile reports and the corpus registry through their own tools. Review the diff: only owner, bucket and faction fields may change.
8. **Name-switch allowlist.** Remove rows that no longer match; add none. Scanned after step 6 (name switches, verdict sites, tuning literals): no row changes.
9. **Docs.** `regional_sovereignty.md` (the "not implemented" note, `:24`, `:31`), ch07, ch03 section 4.1, `docs/world/regional_sovereignty_runtime_contract.md`, the CONFLICTING line under the amendment in `politics-authority.md`. Parity rows SUB-384, TOWN-206 (its `support_boundary`), WORLD-107. A divergence entry with the next free number. For rpg-planner: a note for `mechanisms.yaml:2464`.
10. **Re-check on the final base** (with #1203): new readers of `trust`, `fear` or `resource_competition`, and the hostility tables.

## Not touched

`environment.py`, `region_threat_classifier.py`, `Faction.HERO_GUILD`, the hero_guild faction and its perspective, files of #1203, 8a and R3b, `grade_anchors.json`, and the class column of the tuning-literal lists.

## Acceptance criteria

| criterion | shown by |
|---|---|
| no town held by HERO_GUILD | steps 1-3, 7; build test over every world, liberation tests |
| t0 total and owner's purse equal BASE | step 0 record against head, all 24 worlds |
| residual 0 every tick | the kit's coin rows |
| no movement on `faction_hero_guild_gold` | kit, per-tick key delta |
| t0 and serves tables | investigation sections 1 and 2; repeated from compiled states |
| carry-over | question 4 |
| numbers in `data/` | the only new value is a faction id, in `defaults.yaml` |
| fixtures | ruling 3 |

## Risks

- Forgetting step 7 makes the change look done while every world runs the old owner. The build test reads the committed context for that reason.
- The orc effect may move SimQ in crowded_frontier. Outside tolerance: stop and report, no re-pin.
- Overlap by file with #1203 on `legality.py` readers and `mechanisms.yaml`; this plan edits neither.

## Revert

Revert the PR, including the regenerated `resolved/` files. No migration either way.
