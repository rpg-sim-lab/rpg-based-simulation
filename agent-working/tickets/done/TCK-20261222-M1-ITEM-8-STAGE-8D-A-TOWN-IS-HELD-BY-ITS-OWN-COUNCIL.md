---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL
phase: done
date: 2026-12-22
tags: []
---

# TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL

## Title
Item 8 stage 8d: a town is held by its own council, and its treasury moves to the council's key

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 1-150; layers 4

## Request Summary
Stage 8d of M1 item 8 (TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP). Source: `docs/plans/systemic_world/m1_kernel_spec_item_8.md`, section 3 points 6-7, section 4 "8d", section 5 G4, section 7 rows SUB-384, TOWN-206 and WORLD-107, and section 8. The accepted rule is the amendment "a town is held by its own council" in `docs/world_rules/institutions-politics/politics-authority.md`.

Today a town region belongs to `Faction.HERO_GUILD` at build and at liberation, so taxes, upkeep, quest rewards and `serves()` all go through the hero guild's purse. The guild should own only its building.

rpg-planner (u24) said OK to start on 2026-12-22, by message, on two conditions: it reads this brief before dispatch, and it reads the plan before any `src/` change. G4 below replaces the spec's G4, and the 24,000-tick window is not required (#1093 7836193209: one standard kit per behaviour PR).

## Scope
1. **Region owner at build.** `src/worldbuilding/compiler.py:563` and `src/worldassembly/resolver.py:976` read the town's declared faction. `data/content/world/runtime_regions.yaml` already declares a `controlling_faction` per region (hometown: town_council), which the build ignores: use that declaration if it fits, and do not add a second one. The default is `town_council`. Only town regions start reading it: the same file declares owners for wild and hostile regions too, and those regions keep starting with no owner, as today.
2. **Region owner at liberation.** `src/engine/world_dynamics.py:155-156`, including the string `"HERO_GUILD"` written into the SOVEREIGNTY_SHIFT event. The MONSTER_HORDE side (`:159`, `src/world/influence.py:63`) is item 6 stage R2's and stays.
3. **Treasury.** The town's coin sits under the council's key, with the starting amounts ruled below (`src/core/treasury.py`, `_compile_factions` in `src/worldbuilding/compiler.py:373-395`). Rename the key literals in `src/perf/scenarios.py:448` and `src/perf/governance_scenarios.py:54`.
4. **Bodies.** The three hero_adventurers bodies (`data/content/world_modules/hero_adventurers.yaml`) and `EntityGenerator.spawn_hero` (`src/systems/world_systems/generator.py:150`) take the council's faction. Occupation `hero` is kept.
5. **Relationship rows.** `data/content/social/faction_relationships.yaml` and the group lists in `perspectives.yaml`, as in spec section 8: drop the rows that have a town_council twin, and re-key the two forest_wardens rows.
6. Tests, the three parity rows, the Bible lines (ch07 and `docs/mechanics/regional_sovereignty.md`), and a divergence entry with the next free number at commit time.

## Out of Scope
- Deleting `Faction.HERO_GUILD`, the `hero_guild` faction or `hero_guild_perspective`: stage 8e. Nine or more simulation scenarios still use the perspective.
- `src/world/environment.py` (stronghold aura): R3b removes `get_aura_multipliers`. Do not edit the file.
- A typed treasury per catalog faction: M2.
- Files of #1203, 8a (3e8e9aec3) and R3b (31b046c03).

## Acceptance Criteria
- [x] No town region is owned by `Faction.HERO_GUILD` at build or after a liberation, in any world. (Unit tests for both; every committed world by an integration test. The kit saw no liberation.)
- [x] G4 at t0: total coin equals BASE's, and the town owner's purse equals the town owner's purse in BASE (1,000 in the gate worlds; every world: the t0 table in investigation.md section 1). (Kit: 14 cells equal.)
- [x] G4 on every tick, in each arm: change in total coin = declared mints - declared sinks, residual 0. (Kit.)
- [x] At head, `faction_hero_guild_gold` has no credit and no debit after t0. It may hold coin. (Kit: no movement in 7 head cells.)
- [x] The plan has a t0 table for every world, not only the gate worlds: town owner's purse and total coin, BASE and head. A world whose declared factions make the ruling impossible is listed for rpg-planner to rule.
- [x] A before/after table of `serves()` for every faction in factions.yaml against the town owner (old: hero_guild, new: town_council). It is computed statically. Each changed cell is explained in the PR. (One cell: orc_clan. It decides sales and shifts only, see the correction above.)
- [x] A checkpoint or campaign carry-over that holds `faction_hero_guild_gold` loses no coin, or the plan shows that none can be loaded across this change.
- [x] New numbers live in `data/`. The tuning-literal gate (#1211) passes; only rpg-planner writes law/move/not_tuning.
- [x] Changed fixtures are only those that assert the town's owner or the treasury key.
- [x] Behaviour kit in its own host slot, after R3b's kit, on a base that contains #1203: 7,200 ticks, 3 gate worlds at seed 42; deaths and pairs on seeds 42 and 123; hunger rows mandatory.
- [x] A SimQ pillar outside tolerance, or a new people-on-people fighting pair: stop and report to rpg-planner. No re-pin. (SimQ: 2 FACTION rows moved, reported. New pairs: orc and trio, townsperson and lizardfolk; both reported and accepted.)
- [x] The PR body lists the @slow tests run and the tickets filed. It stops at "ready" until #1203 is merged.

## Related Tickets
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (parent)
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (R2 keeps the MONSTER_HORDE side; whichever lands first, the other rebases)
- TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH (8b, on main)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md
- docs/world_rules/institutions-politics/politics-authority.md
- docs/world_rules/material-economy/economy-exchange.md (EXCH-02)
- docs/mechanics/regional_sovereignty.md
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
- evidence/item8-rule-text-inputs (accepted-v2 rule text, sha256 3bd182b9)

## Related Code Areas
- src/worldbuilding/compiler.py, src/worldassembly/resolver.py, src/engine/world_dynamics.py, src/core/treasury.py
- readers of the owner: src/engine/place_tax.py, src/engine/serves.py, src/engine/town_resolution.py, src/world/influence.py, src/world/region_threat_classifier.py

## Assumptions / Open Questions
Read by rpg-planner-ubuntu on main 5f9962387 by grep and reading; nothing was run.

**The t0 purse: RULED by rpg-planner on 2026-12-22 (message to rpg-planner-ubuntu).** The accepted rule (politics-authority.md, owner #1045 7332882672) says the treasury "pays and receives what it does today; only the owner's name changes. No amount is minted, lost or moved by the change."
- By reading: `_compile_factions` adds 1,000 coin per declared faction to its legacy bucket. All three gate worlds declare hero_guild, forest_wardens and dwarven_mine_clan (bucket HERO_GUILD) and town_council. So BASE starts with 3,000 in the purse towns spend and 1,000 idle in the council's.
- At head the council's purse, which towns spend, starts at 3,000: town_council, forest_wardens and dwarven_mine_clan at 1,000 each.
- hero_guild keeps its own 1,000 under `faction_hero_guild_gold`, idle. Stage 8e removes it with the faction.
- The total is 4,000, as in BASE.

**Correction, ruled by rpg-planner on 2026-12-22:** the gate worlds' purse is 1,000, not 3,000, and all treasuries hold 17,000. The unpopulated wardens' and dwarves' coin sits in the NEUTRAL bucket. The t0 table in investigation.md section 1 replaces the amounts above; the rule is unchanged.

**Orcs: accepted by the owner on 2026-12-22 (#1093 comment 7942190282).** *Correction, 2026-12-23: "you were told towns would stop trade, meals, beds and paid work for orcs. In fact only selling to the town and paid work stop." The sentences below are as first written.* Towns stop serving and hiring orcs, and orcs and the trio become enemies on sight. The PR body discloses both, and that orcs lose a food source (TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH is open).

**The plan answers each of these before any src change:**
1. How does the wardens' and the dwarves' coin reach the council's purse? Changing their `legacy_engine_bucket` to TOWN_COUNCIL in factions.yaml is the plain way, but it also changes the bucket of their bodies. List every reader of the bucket, with the effect. If one changes a decision, bring rpg-planner the alternative.
2. Liberation covers any region, not only towns. Which declared faction does a region with no town get?
3. `src/domains/campaigns/runner.py:66` and `src/testing/scenario_runner.py:59` still build HERO_GUILD bodies: move them, or list them for 8e with the effect.
4. What happens to a checkpoint or a campaign carry-over holding the old key?
5. Who reads the SOVEREIGNTY_SHIFT subject string, and does any reader compare it with "HERO_GUILD"?
6. The `treasury.py` docstring says only HERO_GUILD owns regions: rewrite it.
7. The committed `data/worlds/*/resolved/` files name hero_guild populations. Are they regenerated, and do any pins move?

**Settled by reading; the plan confirms, no more work:**
- Stronghold aura: nothing in `src/` or `data/content/` builds a body with occupation "stronghold", so the aura never applies. R3b deletes it.
- Suppression (`town_resolution.py:120`): `suppression_set` has no writer in `src/` that turns it on, so exempting council bodies has no effect today. The plan states this as latent.
- Relation axes: `src/content_semantics/relation.py` decides on `hostility` and `territorial_conflict` only. No `src/` reader of `fear`, `trust` or `resource_competition` on relationship rows was found; the hits are per-body emotion and per-source trust. #1203 and the town-defence work may add one, so re-check on the final base.

**Later work that may interact:** town defence will scale help by relation (1.0 same faction, 0.8 trusted). The trio joining the council can change it. Whichever lands second discloses it.

## Durable state, lifecycle and clocks
No new durable field. `RegionState.owner_faction_id` keeps its type (the legacy bucket). The town's coin stays in `AuthoritativeState.global_resources`, under another key.

## Problem
A town belongs to the hero guild, so the guild's purse pays the town's upkeep and takes its taxes. The accepted rule says a town is held by its own council.

## Approach
Read the owner from declared data with `town_council` as the default, move the coin to that owner's key, and move the trio into the council. Details go in the plan.

## Revert Path
Revert the PR. A checkpoint written after it holds the council key, so older checkpoints and newer ones do not mix (plan question 4).

## Implementation Notes
- Steps 1 to 6 are coded and step 9's docs are written, nothing run. Step 8 needs no change (three static scans clean). Open at that time: step 0, step 7, all test runs, the SUB-384 parity note (after the compiled check; added 2026-12-23), the `mechanisms.yaml:2464` note for rpg-planner, step 10.
- A town cannot be declared for a faction a region stores as `MONSTER_HORDE` (`orc_clan`, `swamp_tribe`): the build refuses it. This is a storage limit until M2's typed owner, not a world rule (ruled 2026-12-22).
- For the PR body, lizardfolk: in frontier_marches, simq_scale_stress_seed42 and swamp_border_world a lizardfolk is now an enemy to a townsperson. A struck townsperson strikes back only when the existing posture gate accepts the risk (bravery and relative power); a timid one stands and neither strikes nor flees, and by the same formula so does a weaker one (`TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN`). A townsperson may also choose to go and fight a lizardfolk it perceives up to 10 tiles away, before any hit. Not self-defence only (rpg-planner, 2026-12-22). A test pins the range.
- Stage `first` ran 2026-12-22 at f4f458a09: BASE as expected; on head the struck-townsperson kernel test failed. A probe showed why: at bravery 0.0 (the test body's default) the posture is `watch` and `ActionRouter._posture_withholds` withholds the ATTACK in the tick it is chosen; at 0.5, all else equal, it lands. The gate is on main and 8d does not touch it. The test now uses compiled workers of `swamp_border_world`: the first (0.767), the least brave (0.102) and the first at 0.0. The restaged tests have not been run. Never write "townspeople now defend themselves".
- For the PR body, guards (wording accepted by rpg-planner-ubuntu): Fixes a defect rpg-designer found on main: town_council has no relation row toward swamp_tribe, so a town guard (or any townsperson) never counts a lizardfolk as an enemy and does not choose to engage one that attacks the town. The new row town_to_swamp_tribe fixes that. It is wider than self-defence: a council body may also choose to go and fight a lizardfolk it perceives up to 10 tiles away, before any hit (tactics: 5 tiles, or once in a fight). There is no alarm: a guard is not called to an attack elsewhere in town.
  That alarm is step A (bodies that see or hear a hit may come) of `TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT`, in work on u24. Step A only answers attackers the town's holder is hostile to, so this row is what will let guards answer lizardfolk there too.
- Whichever of the two PRs (this one, or the one for `TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT`) lands second reruns the other's scenario tests.
- For the PR body, orcs: today the heroes may already choose to fight an orc they perceive within 10 tiles. New: orcs are hostile to the heroes too, the heroes are hostile to orcs at any distance, and towns stop buying from orcs and stop hiring them. Meals, beds and repairs are still sold to an orc that can pay: those check only the coin trait (TCK-20261109-M1-WHO-A-PLACE-REFUSES). Orcs lose their ways to earn coin in town. With #1203's company count, an orc judges a trio member or a townsperson one band stronger when at least two such companions stand within 4 tiles of it; before, trio and townspeople did not count for each other.
- For the PR body, regenerated files (one line, rpg-planner-ubuntu 2026-12-23): already stale on main, not from 8d: the `person` trait (21 compile contexts), `state_hash` (8 compile reports), `canonical_state_hash` (12) and the order of three terrain warnings (10 worlds).
- The frontier_marches kit cell also counts who strikes first, townsperson or lizardfolk. Townspeople starting most of those fights, or their deaths rising clearly against BASE, is a stop: report it.
- Filed, not built: `TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT`.
- Divergence number: 2.286 (taken at the final merge of main, 1e60394da; 2.284 stays free for u24). Renumbered from 2.282 in: divergence record, ch03, ch07, `regional_sovereignty.md`, the runtime contract, `politics-authority.md`, TOWN-206, WORLD-107.
- Final merge of main at 1e60394daf559a64ab8b29db3ff80c1475c9986f (R3b #1249 and #1241), which is also the BASE of the final kit. Two text conflicts: the divergence list (main's 2.282, 2.283 and 2.285 kept, 8d's entry last) and ch07 section 7 (main's joining limit and 8d's town-holder sentence both kept). `src` merged without conflict; nothing 8d uses was removed on main.
- For the PR body, allies: heroes and townspeople now have one faction, so each counts the other as an ally in the panic ratio (`src/engine/cognition.py:141`) and in grief over a dead ally (`src/systems/world_systems/intake.py:46`). Before, they were neither allies nor enemies.
- For the PR body, refused owner: a town declared for a faction stored as an invader (`orc_clan`, `swamp_tribe` too) fails to build. A storage limit until M2's typed owner; no shipped world declares one.
- For the PR body, default owner: a town region with no declared owner, or not in the region catalog, goes to `default_town_owner` (`town_council`). Today that is `trading_hometown`, in frontier_extended, frontier_living_world, swamp_border_world and urban_political.
- For the PR body, diplomacy: bandit_company and town_council turn HOSTILE sooner, at tick 357 instead of 865 in urban_political seed 42, because fights with the trio now count for the council. Up to tick 356 there are 71 hostile bond records of 0.01 between bandits and town side: base books 58 to town_council and 13 to hero_guild, head all 71 to town_council; the line is above 0.7.
- For the PR body, what HOSTILE changes for bodies at that point: nothing, by reading `src` at cd5fac2f3. No targeting, legality, trade or service code reads the diplomatic state. Its readers are (1) the step to WAR: not measured; WAR not reachable in the current code (TCK-20260915-SENTIMENT-HOSTILE-THRESHOLD-REACHABILITY); (2) `compute_common_enemy_pairs`: two factions both HOSTILE to a third become ALLIED, which can now happen sooner. ALLIED is read by `InformationPropagationService` (critical world events also reach the ally's regions), but that phase is behind `ENABLE_INFORMATION_HUB_ACCUMULATION`, OFF by default, and it needs faction territory, which only a WAR conquest adds; (3) the event extraction and SimQ. First HOSTILE tick per seed: not measured in the long run; traced for urban_political seed 42 only (357 against 865).
- For the PR body, the council's own faction choices (`FactionDecisionPhase`): unchanged, by reading. TRADE_ROUTE needs `tension_level` under 0.3, and that is not the tension the fights raise: fights with the trio raise `pairwise_tension` only. `tension_level` starts from the world file (the same per faction on both sides) and rises only when a resource runs out inside a faction's territory, and no faction has territory without a WAR. So the council cannot stop choosing TRADE_ROUTE sooner. Nothing in `src` consumes a TRADE_ROUTE choice today either.
- `hero_guild` is back in the `wild_beast_pack` and `swamp_tribe` lists of `perspectives.yaml` until 8e (rpg-planner, 2026-12-22, option A): no row covers those pairs, and the campaign and scenario runners, certification and perf still build HERO_GUILD bodies. It departs from spec section 8. A test pins both directions of the faction lookup; `scoped` must also show it failing with the two words removed. For the PR body: a compiled wolf (a body with a diet, in a wild faction) is judged by appraisal, so for wolves the entry is the faction lookup only and does not decide a fight; for lizardfolk it does (rpg-planner-ubuntu, 2026-12-23).
- For the PR body, relations coverage test: the guild has no population any more, so `hero_guild` leaves the test's list of populated factions. On the same 11 factions: 30 of 55 pairs before, 31 of 55 after (at least 28 asked, the same 50% rule). The list is not complete: `wild_fauna` is populated and has no row with a listed faction, and with it the count is 31 of 66 (47.0%). That gap is on main since #536 and 8d does not change it (TCK-20261223-ANIMALS-ARE-A-POPULATED-FACTION-THE-RELATIONS-COVERAGE-TEST-DOES-NOT-COUNT, filed, not closed by this PR).
- For the PR body (rpg-planner-ubuntu, 2026-12-23): risk list yes (fighting); what 8d is expected to move; first strikes from its own kit or scenario. The 7,200-tick run goes to GitHub, against a main batch taken after R3b.
- The step below is DONE 2026-12-23 at 64d7c163a (investigation section 11): only allowed fields moved. Three compile reports went back to main's own seeds (91, 602, 101).
- rpg-planner read the diff at cd5fac2f3 (2026-12-23): OK, no change to src, data or config. Its points: (1) `regional_sovereignty.md` 1.3 now says both ownership rows are designed and not in effect (checked: no spawn or hazard code reads the owner); (2) a dated comment on `regional_sovereignty` in `mechanisms.yaml`, no verdict changed; (3) the xpass is on main too (Test Summary); (4) the kit report also gives orc deaths and first strikes between the trio or townspeople and orcs, as disclosure, not a stop; (5) SimQ on all anchored keys, base 1e60394da (run 51288944931) against head cd5fac2f3 (run 51288951441), compared with `compare_pillar`. Moved rows go into the PR body and the re-pin ticket's table. Stop: a pillar going to no data, or a row not explained by the owner, the trio, orc service or the lizardfolk row.
- **STEP, at the final merge of main (after 8a and R3b), before the final kit** (rpg-planner-ubuntu, 2026-12-22): regenerate all 24 worlds once and compare with the committed files.
  - Why then: the perspectives change left the catalog fingerprint stale in all 24 worlds and the stored perspectives in 6 (frontier_extended, frontier_living_world, frontier_marches, highland_traverse, resource_dense_basin, swamp_border_world), and 8a changes `data/content` again.
  - Allowed to move: `catalog_fingerprint`, `content_fingerprint`, `manifest_id`, the perspective text in `compile_context.json`, and fields that 8a, R3b or #1203 explain, each named.
  - Anything else, above all a population, position, owner, purse or `world.resolved.yaml` value: STOP and tell rpg-planner-ubuntu.
  - Until then, a test that goes red on a stale fingerprint or stored context is reported by name, never cleared by regenerating.
- For the PR's Review notes (text from rpg-planner-ubuntu):
  "Independent adversarial review (owner rule #1093 7607385666): done on the src, config and hand-written data diff at 868818e76, by reading only, by a reviewer that saw no plan and no conclusions. No crash and no dangling id was found in a committed world. Triage by rpg-planner-ubuntu:
  - the faction lookup of `wild_beast_pack` and `swamp_tribe` stopped counting a body still built as HERO_GUILD as an enemy (for a compiled wolf this decides no fight: appraisal does): fixed (rpg-planner ruling, option A), with a test;
  - the treasury text overstated the council's coin: fixed;
  - heroes and townspeople as allies, and the default owner for an undeclared town region: were not disclosed, now are;
  - a hero_guild tension override with no members left in lifecycle_full_coverage_world: listed for stage 8e;
  - the HERO_GUILD aura branch in src/world/environment.py: deleted by R3b;
  - an old checkpoint changing purses: not reachable, nothing in src loads a saved state from a file."
- Long run on GitHub, head cd5fac2f3 (run 51291042786) against base 1e60394da (run 51284656186), 3 worlds, seeds 42 to 49, 7,200 ticks, read by rpg-implementer-ubuntu. Table: branch evidence/8d-town-council-kit-longrun at ddaacac834fdfa428a91ca18244c6d43d3966b8f. rpg-planner: no stop, no change to 8d. For the PR body, verbatim:
  1. "In the crowded village, heroes die twice as often: 9 of 24 before, 18 of 24 after. All three are dead at the end in 6 of 8 runs, before in 2 of 8. Orcs now kill 8 of them, before 0." (the one NEW people-on-people pair)
  2. "The orcs die out in 2 of 8 runs, before in none; the other two worlds do not change in deaths."
  3. "The owner's yes to the orc enmity (#1093 7942190282) was given without these numbers, so the owner can still say no."
  4. "Not known: why orcs and heroes meet earlier."
  5. "New pair: orcs now kill heroes (0 before, 8 after). This is the enmity you accepted on 7942190282." (also in the merge line)
  Also: human deaths 142 to 157 in crowded_frontier, +1.9 per seed with a spread of about 4.4: not clearly up. Lizardfolk and diplomacy: not measured in the long run.
- After lines 3 and 4 were written, the owner heard the hero and orc figures and said to continue to the final kit (#1093 7992329773, relayed by rpg-planner-ubuntu). That is not a yes to the merge. Line 4 is checked again with the kit: orc and trio fights in crowded_frontier 42 and 123, base against head (first striker, tick, strike distance, target distance).
- Final kit, 2026-12-23 19:31 to 22:07: kit 4f97857e0712604af30f3044b08d04889e5b9a0c, 14 of 14 cells rc=0, BASE 1e60394da, HEAD cd5fac2f3, 7,200 ticks. Read by rpg-planner-ubuntu: accepted, no stop condition hit. Its numbers were counted again from the cells and match.
  1. Orcs and heroes, crowded_frontier seeds 42 and 123 together. First striker on base: orc 18, hero 1; on head: orc 4, hero 5. First meeting: tick 984 to 879 (seed 42), 5926 to 325 (seed 123). Heroes killed by orcs 0 to 4, townspeople killed by orcs 8 to 12. Every first strike is at 1 tile. Target distance when recorded, head: 1, 1, 1, 2 and 7 tiles; not recorded for 4 of 9 fights, nor for any of the 19 base fights.
  2. frontier_marches seed 42: orcs strike first in every orc-hero fight (7 to 6); first meeting tick 900 to 568; heroes killed by orcs 0 to 2; hero deaths 3 to 3, town deaths 14 to 14.
  3. "The kit does not explain why orcs and heroes meet earlier. No long chase is seen where the distance was recorded, but 9 of the 15 distances after the change, and all before it, were not recorded."
  4. Lizardfolk: one fight with a townsperson (base none), at tick 430; the lizardfolk struck first and the townsperson killed it; no town or hero death by lizardfolk. It is a new people-on-people pair, accepted by rpg-planner-ubuntu. One fight is too few to say who usually starts them.
     For the PR body: "New pair in frontier_marches: one fight between a townsperson and a lizardfolk (0 before); the lizardfolk struck first and the townsperson killed it. Accepted by rpg-planner-ubuntu."
  5. frontier_living_world and urban_political: no orc fights, hero and town death totals unchanged.
  6. Coin (G4), every cell: total equal at t0 in both arms, the towns' purse 1,000 in both, residual 0 on every tick, nothing minted. `faction_hero_guild_gold` does not move on head.
  7. No region changed owner in any cell, so liberation to the council is not measured by the kit.
  8. A "fight" is strikes with no quiet gap of 20 ticks. On base an orc hits a hero about every 22 ticks without an answer, so one long exchange counts as many fights; strikes are the steadier number: crowded_frontier orc on trio 18 (0 kills) to 20 (4 kills), trio on orc 5 to 11.
  9. Starving (hunger 95 or more), share of samples, base to head; one run per seed, no trend claimed. Orcs: marches 2.8% to 10.4%, crowded 42 43.6% to 46.1%, crowded 123 63.8% to 61.5%. Townspeople: crowded 42 0% to 12.6%, crowded 123 13.3% to 6.2%, marches 0% to 0%.
  10. Orc service: accepted TOWN_SERVICE results marches 32 to 27, crowded 42 3 to 3; SHOP_SELL 5 to 0 and WAGE 6 to 0 (marches). `building_services.service_building` asks `serves()` for a sale only and `work_shift` for a shift. Which service the 27 were, and at which building, is not in the records.
- For 8e, listed in the kernel spec's 8e section: those two entries and their test, and the `hero_guild` tension override in `data/worlds/lifecycle_full_coverage_world/world.yaml:46`.
- For 8e: the archetype `adventurer_hero` still names `hero_guild`; only its species is read.
- Steps 1, 2, 3 and 5: `region_holder` / `region_holder_bucket` in `src/content_semantics/faction.py`, `default_town_owner` in `defaults.yaml`, build, liberation, the two buckets, `treasury.py` docstring, the two perf files.
- The committed `resolved/` files still name the old owner until step 7.

## Test Summary
- Result: final kit 14 of 14 cells ran, coin residual 0 on every tick, accepted by rpg-planner-ubuntu; test.yml run 51288607636 on cd5fac2f3 green; 2,341 passed and 0 failed on the host after the merge of main; SimQ 2 of 891 rows moved.
- Known gap: 3 slow long-run certification tests FAIL on the 600 s limit; the pure-stability one also fails on BASE, the other two were not run on BASE.
- Known gap: 4 slow tests FAIL on known reds: 3 grade guards in test_corpus_diversity.py (R3b) and behavioral_5k.
- Known gap: why orcs and heroes meet earlier is not explained; a liberated region going to the council was not seen in the kit.


After the final merge of main (2026-12-23, 15:23 to 15:37, head 4e4bda20a, BASE for the kit 1e60394da), without the slow marks: 2,341 passed, 0 failed.

| directory or file | passed | not run (slow) | other |
|---|---|---|---|
| tests/unit/world | 783 | 0 | |
| tests/unit/worldassembly | 183 | 34 | |
| tests/unit/worldbuilding | 438 | 1 | |
| tests/unit/content | 430 | 0 | |
| tests/unit/content_semantics | 28 | 0 | |
| tests/integration/world | 24 | 3 | |
| tests/integration/worldassembly | 177 | 0 | |
| tests/mechanic_scenarios | 253 | 6 | 2 xfailed, 1 xpassed |
| tests/tools/test_corpus_registry.py | 12 | 0 | |
| tests/unit/observability/test_event_extractor_characterization.py | 13 | 0 | |

The xpass is on main too: main's run 51284517392 at 1e60394da has 1 xpassed in the job that runs `tests/mechanic_scenarios`, and `test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at` is the only non-strict xfail there (a strict one would fail). Not from 8d.

The final CI of cd5fac2f3 is green: test.yml run 51288607636, 0 failed jobs, the same job list and results as main's 51284517392 at 1e60394da.

`slow` on cd5fac2f3, 2026-12-23, 15:38 to 17:21, all groups ended. Engine group: 9 passed, 3 failed, 1 teardown error; `test_long_run_pure_stability`, `test_long_run_runtime_stability` and `test_long_run_determinism_parity` (tests/certification/test_cert_long_run_stability.py) hit the test time limit, and `test_multi_hero_500_tick_run` (tests/unit/social) reports 6 leaked QueueDrainWorker threads at teardown. See the control runs below. behavioral_5k failed (known red, TCK-20261007-BEHAVIORAL-5K-REBASELINE-AFTER-THE-STARVATION-CHAIN-LANDS: alive_avg 21.32 against 18.34, quest_active_count 15.52 against 6.16). Integration kernel 7 passed; campaigns 12 passed, 1 xfailed; scenarios 31 passed, 1 skipped, 1 xfailed; arena 7 passed; simq cohort 1 passed. First two groups: slow-scenarios 5 passed, 1 xfailed; slow-world 35 passed, 3 failed. The 3 are R3b's known reds in `tests/unit/worldassembly/test_corpus_diversity.py` (urban_political 123 500t cognition, urban_political 42 1000t social, frontier_living_world 123 200t combat and narrative); their SimQ rows are the same on 1e60394da and cd5fac2f3. SOCIAL reads 13.776 in SimQ and 14.018 in the slow test, the same two figures as R3b's: tests run with hardcoded item prices (TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES).

Control runs for the engine group, 2026-12-23, 19:20 to 19:31, one at a time:

| run | result |
|---|---|
| BASE 1e60394da, `test_long_run_pure_stability` alone | fails on the same 600 s limit; last logged tick 734 of 5,000 (cd5fac2f3 in the `slow` run: 769). The QueueDrainWorker teardown error appears here too |
| cd5fac2f3, `tests/unit/social/test_multi_hero.py` alone, slow included | 3 passed in 4.85 s, no teardown error |

So the pure-stability timeout is on main too. The thread check runs once at the end of a session and is charged to its last test; the error does not come from `test_multi_hero.py`, and the timed-out tests are the likely source (not traced). `test_long_run_runtime_stability` and `test_long_run_determinism_parity` were not run on BASE. CI skips all three (`CI=true`), so main's own runs say nothing about them.

SimQ, all 81 anchored keys, 2026-12-23: base run 51288944931 at 1e60394da against head run 51288951441 at cd5fac2f3, compared with `compare_pillar` (base row as anchor, no pin). 2 of 891 rows moved, no pillar lost its data.

| row | base | head | verdict |
|---|---|---|---|
| urban_political_seed42_500t FACTION | no data (1 event) | C -0.0868 (4 events) | moved: gained data |
| urban_political_seed42_1000t FACTION | C -0.0358 | C -0.0868 | moved: score |
| urban_political_seed42_2000t FACTION | C -0.0358 | C -0.0620 | within tolerance |
| frontier_marches_seed42_200t FACTION | no data (0 events) | no data (1 event) | within tolerance |

Cause in urban_political, traced by replaying both shas: bandit_company and town_council turn hostile at tick 357 instead of 865. The trio's 13 hostile bond records with bandits up to tick 356 count for the council (tension 0.71, line 0.7) instead of for hero_guild (0.58 and 0.13). In the 1,000-tick replay fights, kills and event counts are the same in both arms. In frontier_marches the new event is the same pair turning tense at tick 135; that the trio causes it there too is an inference, its tension sum was not traced.

Stage `early` (2026-12-23, head 2d0491ddc): the words-removed red proof failed in its 2 cases as expected; the 3 @slow tests of `tests/mechanic_scenarios` passed. Those 3 cover recorded deaths and a region search, so they show no breakage, not that 8d's own behaviour works.

Stage `first` of the test plan, 2026-12-22, BASE a166462ad, before `scoped` and `slow`.

| start | head | result |
|---|---|---|
| 20:11 | f4f458a09 | 1 failed, 20 passed on head: the townsperson struck by a lizardfolk did not strike back, because the posture gate on main withholds the blow at bravery 0.0. Restaged with compiled workers in 4f68bfb12. BASE failed as expected; diversity, registry and committed towns 127 passed. |
| 21:28 | 4f68bfb12 | Head 23 passed, then the script stopped (exit 72) before any BASE test: the 20:11 BASE run had left `data/runs` in the scratch BASE export, and the check that BASE is unmodified refused it. `src` and `data` were otherwise identical. The folder was moved aside, not deleted; the script was not changed. |
| 21:29 | 4f68bfb12 | Whole stage again. Head 23 passed. BASE red proof: scenario 7 failed and 1 passed (the nobody-holds control), relations 7 failed and 2 passed (a lizardfolk at 11 tiles). Diversity, registry and committed towns 127 passed. Every test matches the expected line. |

Fast tests on GitHub, 2026-12-23: test.yml run 51241304486 at 5ed69a450 (owner yes for the push and this run), 4 reds, all from 8d; main is green at a166462ad. rpg-planner-ubuntu ruled each one the same day.

| red | got | change |
|---|---|---|
| `test_gate_worlds_t0_identity_unchanged`, urban_political and crowded_frontier | (HERO, TOWN_COUNCIL) 3, pinned (HERO, HERO_GUILD) 3 | re-pinned: the three heroes are of the town council |
| `test_faction_relationships_coverage_meets_threshold` | 31 of 66, asked 33 | `hero_guild` out of the list, 28 of 55 asked |
| code health, `resolve_dynamics` | 271 lines, ceiling 270 | `_new_holder_on_liberation` split out, no behaviour change, ceiling unchanged |

"Import contracts" and "Package registry" were skipped in that run because the code health step before them failed. The second run, 51244414328 at 2e8df0011 (owner yes for the push and this run), is green: every lane, 0 failed, and "Import contracts" and "Package registry" ran. It does not replace the CI of the final head.

## Files Changed
- src: `content_semantics/faction.py`, `content_semantics/defaults.py`, `content/schema.py`, `content/reference_graph.py`, `core/treasury.py`, `engine/world_dynamics.py`, `worldbuilding/compiler.py`, `worldassembly/resolver.py`, `systems/world_systems/generator.py`, `perf/scenarios.py`, `perf/governance_scenarios.py`.
- data: `defaults.yaml`, `social/factions.yaml`, `social/faction_relationships.yaml`, `social/perspectives.yaml`, `world_modules/hero_adventurers.yaml`, the resolved files of all worlds; `config/simulation_quality/corpus_registry.yaml`.
- docs: ch03, ch07, `regional_sovereignty.md`, the runtime contract, `politics-authority.md`, divergence 2.286, parity TOWN-206, WORLD-107 and SUB-384, the item 8 spec, a dated comment in `registries/mechanisms.yaml`.
- tests: four new files and six changed ones.

## Completion Summary
A town is held by the council its content declares, at build and after a liberation; the coin moved to the council's key with nothing minted or lost; the three heroes are council people. Orcs and heroes are now enemies, which kills more heroes in crowded_frontier (9 of 24 to 18 of 24). Towns stop buying from orcs and hiring them; meals, beds and repairs are still sold to them.
