---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
date: 2026-12-17
tags: []
---

# Investigation: name-branch inventory (Scope step 1 only)

Tree: origin/main `3699fa408`, branch `rpg-m1-item6-name-branch-inventory`. No code changed, nothing from `src/` imported or run.

## Method and limits

- `search_docs` and `graphify query` first, then the probe (`python3 -B -m tools.test_architecture.name_switch_scan`, AST only): 138 switches, 128 gating, 10 excluded; 119 allowlist rows.
- Independent sweep: an AST pass for role, faction, species and label string literals, `EntityRole.`/`Faction.` uses and int compares, minus probe hits; then greps for name-keyed reads, `.identity.role`, enum import aliases, tags and prefixes, and flag and caller checks.
- **Labels:** every cite is **inspected** (read or grepped in this tree). "live", "dead" and flag reach are **inferred** from callers and flag text; nothing was executed.
- **Not caught:** names built at run time (f-strings, concatenation), branches on a value copied through several functions, reflection, reads keyed on ids that are not in roles/factions/species content, behaviour chosen by YAML tables read by id (not traced table by table), and branches on `class_id` or on traits. Excluded packages (build, observability, perf, certification, api) were swept only where the spec or item 8 names them. Ubuntu work not pushed to this clone is not seen.

## Categories and columns

1 = privilege to remove. 2 = re-ground on real state (rule: CAUSE-04 capability gates are real state; ID-02 identity is not role or faction). 3 = harmless naming, leave. Owner: `6` = this ticket's stage, `R3a` = TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF, `8` = item 8 (stage named), `7` = item 7 (why-it-fights). Rows owned by `R3a` or `8` are not to be counted again in this ticket. "missed" = the probe does not report it. Paths are under `src/`.

Grouping follows `m1_kernel_spec_items_2_6.md` (R1, R2, R3 points). One change from that file, per rpg-planner: item 2 point 7 (same-faction no-predation, faction-first for monsters) sits in R2.

## Already merged (not listed as live)

- Kind = species steps 1-5 (#949, #952, #965); XP for a kill reads level and species power band, not role (#1052).
- R1 slice 0 (#1048): `species.home_range` and a home position at placement; nothing reads the range.
- Item 8: the four death readers no longer read `entity_role` (TCK-20261216-NO-DEATH-READER-...); stage 8a0 (#1141). 8a has not merged (`occupation_set` has no hit in `src/`). R3a has not merged (rows below still present).
- Item 7: rule text only (#1047); no `fight_reasons` in `src/` or `data/content`.

## R1: camp tether to home range (spec R1 points 1-4)

Blast radius: bodies made by the run-time spawner (camp spawns, boss, territory offspring) get a leash of 8 or 10; compiler-placed bodies have leash 0, so no tether. Readers of the leash (tactical_hold, rpg_depth, way_in_range, opening_steps, search_cells, candidate_selector) are not name branches; R1 point 4 re-keys them.

| id | site | reason | cat | owner |
|---|---|---|---|---|
| R1-01 | `systems/world_systems/generator.py:178` | `spawn_monster` path sets leash 10 by spawn path (missed: not a name compare) | 2: species `home_range` | 6 |
| R1-02 | `systems/world_systems/generator.py:209` | second spawn path, leash 10 (missed) | 2: same | 6 |
| R1-03 | `systems/world_systems/generator.py:237` | `spawn_goblin` leash 8, by kind (missed) | 2: same | 6 |

`worldbuilding/camp_food.py:15` assumes the 8-tile figure; it moves with R1-03 (not a row: no branch).

## R2: faction and monster names (spec R2 points 1-4, plus item 2 point 7)

Blast radius: every world with factions. Hostility rows are on the combat and perception decision path. The legacy bucket fallbacks run only when a faction has no catalog definition or perspective.

| id | point | site | reason | cat | owner |
|---|---|---|---|---|---|
| R2-01 | 1 | `content_semantics/faction.py:112-118` | faction bucket by substring of the id; callers `engine/place_tax.py:49`, `world/region_threat_classifier.py:157,161`, `worldbuilding/compiler.py:79`, `worldassembly/resolver.py:968,1057,1091` | 2: declared faction id | 6 |
| R2-02 | 1 | `worldbuilding/compiler.py:82-88` | build-time duplicate of R2-01 (missed: excluded package) | 2: same | 6 |
| R2-03 | 2 | `content_semantics/faction.py:134-136` | alignment bucket guessed from the legacy enum | 2: declared `alignment_bucket` | 6 |
| R2-04 | 2 | `content_semantics/faction.py:165` (reached also from `relation.py:259`) | MONSTER_HORDE hostility fallback | 2: declared relations / fight reasons | 6, with 7 |
| R2-05 | 2 | `world/region_threat_classifier.py:158,162` | hostile/friendly by faction literal | 2: `alignment_bucket`; :162 "settled" = town owner | 6; :162 cited by 8d |
| R2-06 | 2 | `world/regional_sovereignty.py:88` | debuff if owner is MONSTER_HORDE; dead (no caller of the service in `src/`: grep `RegionalSovereigntyService` hits only its own file) | 1 | 6 (goes with R3a's service removal) |
| R2-07 | 2 | `world/creature_territory.py:53` | "anchored" = role MONSTER; flag `ENABLE_CREATURE_TERRITORY_LIFECYCLE` default OFF | 2: has home range and home position | 6 |
| R2-08 | 2 | `ai/goals/adventure_scorer.py:312`, `domains/adventure/generator.py:135` | missing identity defaults to MONSTER, then compared | 2: hostility relation; no identity is a defect | 6 |
| R2-09 | 2 | `systems/world_systems/generator.py:29-41` | spawn label to faction id table in code | 2: content table | 6 |
| R2-10 | 3 | `engine/world_dynamics.py:156-161`, `world/influence.py:63` | region owner written as enum literal (a write, not a branch) | 2: faction id from content | 8 (8d) HERO_GUILD side; 6 MONSTER_HORDE side |
| R2-11 | 3 | `worldbuilding/compiler.py:554`, `worldassembly/resolver.py:975` | town owner = HERO_GUILD (write; missed) | 2: town's declared faction | 8 (8d) |
| R2-12 | 4 | `engine/combat_rewards.py:46-51` (`HERO_KILL`) | victim role HERO picks a x50 gold class | 1 (see Questions) | 6 (Q8(a)); TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE |
| R2-13 | 4 | `engine/combat_rewards.py:40-45` (`MONSTER_KILL`) | reward class by victim role | 2: defeated body's band and level | same as R2-12 |
| R2-14 | item 2 p7 | `engine/hostility.py:106-107` | same-faction bodies never hunt each other (compares ids, no literal; missed) | 2: why-it-fights plus appraisal; faction stays for people | 6 |
| R2-15 | item 2 p7 | `engine/hostility.py:101-102` | faction verdict is ordered first, for monsters too (missed) | 2: declared fight reason | 7 builds it; 6 records |

## R3: hero and occupation names (spec R3 points 2-4)

Blast radius: role HERO comes from `legacy_engine_role: HERO` (roles hero, mage, hunter, shaman); item 8 counts the `hero_adventurers` module in 10 world files. WORKER, GUARD, SHOPKEEPER and CITIZEN bodies are in ordinary town worlds. Adventure scoring is reached by `AdventureGoalScorer` without a flag (`adventure_scorer.py:116-121`).

| id | spec bullet | site | reason | cat | owner |
|---|---|---|---|---|---|
| R3-01 | movement priority | `engine/legality.py:519-520` | HERO +100, MONSTER +50; read at `movement.py:330` | 1 | R3a |
| R3-02 | movement priority | `engine/occupancy_snapshot.py:33,35` | same priority in the snapshot | 1 | R3a |
| R3-03 | level-up | `engine/evolution.py:99` | only HERO gets AP and skills | 2: wits band medium or more (owner 12-02) | TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE |
| R3-04 | tax | `world/regional_sovereignty.py:48` | only heroes taxed; dead (no caller) | 1 | R3a |
| R3-05 | debuff | `world/regional_sovereignty.py:82` | only heroes debuffed; dead (no caller) | 1 | R3a |
| R3-06 | stronghold aura | `world/environment.py:83,86` | HERO_GUILD slowed near a `stronghold`; caller `movement.py:374`, branch inert (spec: no writer since D71) | 1 | 6 |
| R3-07 | calamity | `world/calamity.py:103` | hero death raises calamity; **no caller** (`apply_calamity_consequences(` hits only its def) | 2: subject of standing (none yet, so remove) | 6 |
| R3-08 | adventure matching | `domains/adventure/scoring.py:229` | only heroes get quest capability matching | 2: adventuring occupation plus skills | 6 (item 8 cites) |
| R3-09 | adventure matching | `domains/adventure/scoring.py:252-255` | every non-HERO's quest benefit x0.5 (the `else` of :229) | 1 | 6 |
| R3-10 | adventure matching | `domains/adventure/scoring.py:456` | x1.10 quest score for HERO | 2: adventuring occupation | 6 |
| R3-11 | adventure (item 8 point 4) | `domains/adventure/scoring.py:206` | HERO +3.0 on COMMISSION_QUEST (missed: alias `_ER`); dead, the only caller passes `faction_directives=None` (`adventure_scorer.py:170`) | 2: adventuring occupation | 6 |
| R3-12 | adventure (item 8 point 4) | `ai/goals/adventure_scorer.py:64-65` | HERO fallback picks the hero cognition profile; covers bodies with no `role_id` | 2: build sets `role_id` / profile | 6 |
| R3-13 | routine boosts | `systems/world_systems/routine.py:123` | WORKER +15 on HARVESTING | 2: occupation "worker" | 6 |
| R3-14 | routine boosts | `systems/world_systems/routine.py:119,121,125` | SHOPKEEPER, HERO, GUARD boosts; spec says they match no goal (not re-verified here) | 1 | 6 |
| R3-15 | birth lean | `core/builder.py:709` | child leans to combat if both parents HERO; live on births | 1 | 6 |
| R3-16 | `_PERSON_ROLES` | `engine/biological_needs.py:41-44` (read :84) | person needs by role for bodies with an unknown species | 2: `keeps_coin` (decision 43) | 6 |
| R3-17 | occupation change | `ai/goals/occupation_change_scorer.py:14-18,33` | only CITIZEN may change; destinations are role enums | 2: occupation, destinations from content | 8 (8a writes); 6 removes reads |
| R3-18 | coming of age | `ai/coming_of_age.py:27,33-35` (role compares :65,:82) | role pool and trait weights keyed on role | 2: same | 8 (8a writes); 6 removes reads |
| R3-19 | coming of age | `systems/lifecycle_systems/lifecycle.py:294` | only a CITIZEN child comes of age | 2: occupation / person species | 8 (8a writes); 6 removes read |
| R3-20 | occupation change | `systems/strategic_systems/intelligence.py:1200` | career change refused unless CITIZEN | 2: occupation | 6 |
| R3-21 | occupation density | `world/occupation_config.py:7-11` | density table keyed on role (read by R3-17, R3-18) | 2: content occupation ids | 6 |
| R3-22 | point 3 | `engine/tactical.py:360,416,526,567,589,644,659,668,797` | combat stance VANGUARD/PROTECTOR/SKIRMISHER; derived from attributes (`progression/leveling.py:168-177`), not from EntityRole | 3 | 6 (allowlist reason) |
| R3-23 | point 3 | `domains/cooperation/evaluators.py:164-172`, `providers.py:130-133` | partner fit by stance (same derivation) | 3 | 6 (allowlist reason) |
| R3-24 | item 8 cites to R3 | `domains/perception/filter.py:84` | `signal.kind` "HERO"/"MONSTER" never produced (item 8: dead) | 3 (dead; delete) | 6 |
| R3-25 | item 8 cites to R3 | `observability/event_shapers.py:342`, `observability/extraction/combat.py:83` | reporting labels on occupation "hero" | 3 | 6 |

Point 4 (EntityRole end state) is answered under Questions.

## Uncovered by the kernel spec: for rpg-designer to rule

R3 point 1 puts the probe's HERO/CITIZEN/WORKER/GUARD/SHOPKEEPER rows into the inventory but gives no category ruling for these. The category and stage below are proposals.

| id | site | reason | cat | proposed stage | live? |
|---|---|---|---|---|---|
| U-01 | `domains/cooperation/providers.py:118` | **int literal** `role != 1`: a hostile body stays a partner candidate if it is a SHOPKEEPER (missed) | 1 | R3 | yes, `ENABLE_SOCIAL_COOPERATION` default ON |
| U-02 | `domains/cooperation/providers.py:140`, `evaluators.py:195` | SHOPKEEPER silently costs 20 gold as a "hireling" (missed; TODO in code) | 1 (or 2: a hire contract) | R3 | yes |
| U-03 | `domains/adventure/scoring.py:194` | GUARD patrol boost (missed: alias) | 2: guard occupation / duty | R3 | dead (directives None) |
| U-04 | `domains/adventure/scoring.py:199` | SHOPKEEPER trade-route boost (missed: alias) | 2: occupation | R3 | dead (same) |
| U-05 | `engine/military_conflict.py:139` | only role GUARD bodies defend a region | 2: guard occupation or membership | R3 | yes when factions are at war |
| U-06 | `economy/vacancy.py:12,33` | vacancy event only for SHOPKEEPER, WORKER | 2: occupation | R3 | yes (`lifecycle.py:355`) |
| U-07 | `systems/social_systems/party_composition.py:53-70` | party role from the **occupation** label (16 names incl. hero, hunter) | 2: skills / stance | R3 | yes (`groups.py:395`); item 8's inventory marks :63 dead, see Surprises |
| U-08 | `content_semantics/role.py:24-36`, `worldbuilding/compiler.py:57-68` | EntityRole by substring of the role id, at build | 2: declared `legacy_engine_role` | R3 (after readers) | yes, build path |
| U-09 | `content_semantics/role.py:65,72,79` | `is_combatant` / `is_civilian` / `is_worker`: no caller in `src/` | 3 (dead; delete) | R3 | dead |
| U-10 | `entities/identity_resolver.py:15-27` | enum-to-id projection (probe excludes it) | 3 | 8e / R3 | yes |
| U-11 | `engine/semantic_entity_index.py:145` | index keyed on role; `by_role_class` has no caller outside the file (missed) | 3 | R3 | index built, unread |
| U-12 | `world/creature_territory.py:23-26` | maturity rate keyed on occupation label goblin_warrior / orc_warrior (missed: table name) | 2: species value | R2 | flag OFF |
| U-13 | `systems/world_systems/navigation.py:41-43` | WORLD_BOSS target branch; the only caller (:97) passes "TOWN" | 3 (dead) | R2 | dead |
| U-14 | `world/boss.py:105`, `world/threat.py:31` | boss control by species name `world_boss` | 3 | R2 or boss design | `ENABLE_WORLD_BOSS_SPAWN` OFF |
| U-15 | `world/boss.py:214` | lair occupant by species name `dragonkin` | 2: declared lair per species | R2 or boss design | same flag |
| U-16 | `worldgeneration/generator.py:167-198`, `worldbuilding/schema.py:38`, `recipe.py:16`, `quests/generator.py:84` | names in build-time generation and a quest template (missed; not tick decisions) | 3 | none | build / content |

## Counts (rows)

| group | rows | cat 1 | cat 2 | cat 3 | owned by R3a / 8 / other ticket only |
|---|---|---|---|---|---|
| R1 | 3 | 0 | 3 | 0 | 0 |
| R2 | 15 | 2 | 13 | 0 | R2-11 (8), R2-15 (7); R2-10 split with 8 |
| R3 | 25 | 8 | 13 | 4 | R3-01, 02, 04, 05 (R3a), R3-03 (level-up ticket); R3-17..19 split with 8a |
| Uncovered | 16 | 2 | 8 | 6 | none |
| total | 59 | 12 | 37 | 10 | |

## The ticket's two questions (recommendations, not rulings)

- **HERO_KILL: recommend category 1.** Inspected: the XP multiplier is already gone (#1052, so the ticket's "xp 20 / 10" is stale); `gold_multiplier` and `gold_eligible` are read nowhere outside `combat_rewards.py`; `classify_defeated_target` supplies trace keys only (`combat.py:213, 293, 382`). So it is no difficulty signal today. Difficulty already comes from level and species band, and owner Q8(a) (#715 6937049127) keys the reward to those.
- **EntityRole.HERO: recommend it can go, but last.** Keep it as build-time classification until R3, R3a and item 8 bring decision readers to 0; then delete it (8e or an R3 closing step), once (a) builders stop mapping hero/mage/hunter/shaman to HERO and (b) every body has a `role_id` or profile (R3-12 depends on the fallback). Do not renumber the other members: the int value is in state (its default is 0 = HERO), campaign carry-forward and the role index, so digest and save effects need their own check (inferred).

## Rule violations to take to rpg-designer

- U-01: a role number overrides hostility (CONFLICT-03, ID-02).
- U-02: a role change silently turns a person into a paid hireling (CAUSE-04).
- R2-14: confirm that dropping same-faction no-predation is meant for non-people only (spec item 2 point 7 keeps faction for people).

## Surprises

- The probe misses enum **aliases** (`_ER.`), int literals (`role == 1`) and tables whose name has no role/kind word. "Allowlist empty" would not meet the acceptance criterion; the probe needs these three shapes (testing-planner owns the test).
- `party_composition` reads `occupation_of()`, so item 8's "D" (dead) for its `:63` line looks wrong; occupations `hero` and `hunter` exist in content. Inferred; a run would settle it.
- `calamity.apply_calamity_consequences` and the whole sovereignty service have no caller; R3-07 needs deletion only.

## Open questions

1. U-01 to U-07: category and stage (rpg-designer).
2. R2-12: does this ticket or TCK-20261203-KILL-GOLD own removing the gold fields?
3. R3a's order names "the held-pursuit P1" and a re-anchor merge gate; not checked here.
4. R1 point 2 says home = camp or den position; slice 0 uses the placement tile. R1 must decide.
