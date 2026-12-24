---
status: active
layer: mechanics
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
date: 2026-12-24
tags: [progression]
---

# Investigation: who earns and spends attribute points, the two level-up paths, options for one rule

Tree: main `a8d691181`, branch `rpg-level-up-gains-read-no-role`. Every finding is **inspected** (source read). Nothing was executed: no pytest, no kit, no probe.

## 0. An owner answer already covers the main question

Item 8 Q6 A, owner 2026-12-02 (#1045 7332882672, comment fetched): "Wits medium+. Wits is a declared property; there is no person class."

- Rule text: `docs/world_rules/capability-progression/capability-progression.md:61-63`. "Every subject that rises a level grows. A subject whose wits band is medium or more receives points and spends them by its own choice; any other grows by its body's aptitude, as now."
- Code is assigned to this ticket: `docs/plans/systemic_world/m1_kernel_spec_item_8.md:69` and `:154`. Own-job count G8 (`:140`): a body below the band holding unspent points after a level-up: 0.
- Also noted in `docs/mechanics/01_entity_anatomy.md:158`.

The ticket text asks for a design choice as if none existed. The choice left open is **how points get spent**, how many there are, and who learns skills.

## 1. Which bodies earn points, and which spend them

**Earn (live path):** only bodies with `EntityRole.HERO` (`src/engine/evolution.py:98-111`): `ap_per_level` 5 per level, plus `milestone_ap` 5 at every 5th level (`data/content/progression/progression_settings.yaml:44-46`).

- "HERO" is wider than adventurers: `data/content/social/roles.yaml` maps `hero` (:9), `mage` (:130), `hunter` (:185) and `shaman` (:195) to legacy HERO. So human mages and the lizardfolk shaman archetype (`data/content/entities/entity_archetypes.yaml:300-304`) take the hero branch.
- Every other body earns none (`evolution.py:112-120`). XP itself reaches any body (levelling step 2, parity row at `docs/parity_ledger/progression.yaml:696`).

**Spend: nobody, in a default world.** Two spenders exist and neither runs:

1. `CoreActions.execute_allocate_ap` (`src/engine/domain/core_actions.py:360-389`, routed at `action_router.py:92-93`). No code in `src/` or `data/` builds an `ALLOCATE_AP` payload.
2. `ProgressionConversionPhase` (`src/engine/pipeline.py:398-399`) is behind `ENABLE_PROGRESSION_EVOLUTION`, default OFF (`src/domains/optimization/feature_flags.py:58`). Even ON, it removes 1 point and adds no attribute (`src/domains/progression/resolver.py:82-92`).

This is DEV-004 (`docs/guidelines/intentional_divergences.md`, "DEV-004").

**Also:** `execute_allocate_ap` handles only `strength` and `vitality` (`core_actions.py:376-381`); any other attribute name takes the points and gives nothing.

## 2. The two level-up paths

| | A: `EvolutionSystem.evaluate` | B: `LevelingService._execute_level_up` |
|---|---|---|
| Code | `src/engine/evolution.py:23-140` | `src/progression/leveling.py:63-81` |
| Caller | `src/engine/pipeline.py:393`, unconditional | `process_progression` (`leveling.py:32-55`), called only by `RewardPatch.apply` (`src/engine/patches.py:757-765`) |
| Role read | yes (`:99`) | none |
| AP | hero only, with milestone AP | every body, no milestone AP |
| Attributes | non-hero only: str 5, vit 5, end 2, times aptitude, per level | none |
| Skills | hero only | returned (`leveling.py:80`) but **dropped**: the patch copies level, XP and AP only (`patches.py:761-765`) |
| Levels per call | chains, cap 100 (`evolution.py:59-70`) | one, cap 99 |

**Live in a default world:** A is. B is not reached in a normal tick: every XP reward reaches the update before phase `evolution` (`src/engine/economy.py:366-367`, quest rewards at `pipeline.py:365`), and A sets `reward.xp_gain` to 0 (`evolution.py:82-84`) before apply. Fight and kill XP arrive as `evolution_points_delta` (`src/core/conservation.py:240`). B remains reachable when an update is applied without the pipeline (tests do this, e.g. `tests/unit/progression/test_rpg_advancement.py:144-159`) or for an entity A skips as inactive (`evolution.py:30-31`; I did not find a producer of that case).

### What a level is worth today

- **Non-hero:** +12 attribute points across three stats. Derived (`src/core/derived_stats.py:16-18`): about +11 max HP, +2 to +3 attack, +1 to +2 defence.
- **Hero:** 5 points that are never spent, so **no attribute, attack, defence or max-HP growth from levels**. It gets skills (level 2, 5, 10) and the full heal.
- **`hp_per_level: 20` has no lasting effect for anyone:** it is an `hp_delta` (`evolution.py:122`), and a level rise then sets hp to max (`src/engine/apply.py:689-692`). It never raises max HP.

## 3. Options

Wits can be read without new state: `get_kind_properties(species_of(entity))` then the band index, as `src/engine/power_judgement.py:91-94` does. An undeclared species or wits reads as below the band. Medium or large: human, goblin, orc, elf, dwarf, lizardfolk, spirit, dragonkin. Small: wolf, spider, undead, troll, slime, small_plant_eater (`data/content/living/species.yaml`).

Common to A and B: the role read at `evolution.py:99` goes (the builders' HERO role itself stays; R3 owns it); one gains function in `src/progression/` serves both paths, or B stops levelling.

### A (recommended): Q6 as answered, with a small spender in the same step

A medium+ body receives points and, in the same level-up, splits them by its own state (for example its `tactical_role`: vanguard toward strength, protector toward vitality). Others grow by aptitude.

- **Heroes:** start growing. Today they do not.
- **Townspeople and people-kinds (goblin, orc, ...):** same total growth if the budget matches, but spread by their own leaning. **With today's 5 points against 12 aptitude points, clever bodies would grow about half as fast as wolves.** The budget needs a new data value (my first guess: 12 per level, no milestone extra).
- **Wild creatures (small wits):** unchanged.
- **Skills:** give them to medium+ only (a role-free version of today). This newly gives goblins and townspeople `power_strike` at level 2, which tactics use (`src/engine/tactical.py:728`).
- **Durable state:** none new (`unspent_ap`, attributes, `learned_skills` exist). The spend must cover every attribute it can choose.
- **Open:** whether a rule in the evolution phase counts as "its own choice". A spend decided by the brain fits #1045 7548260204 better, but it is cognition work and is held (#1093 8024823309).

### B: aptitude growth for everyone now, points when the brain can spend

Both paths grant aptitude growth, no AP.

- **Heroes:** grow like everyone else. **Townspeople, wild:** unchanged.
- **Skills:** medium+ learn them (or everyone; designer's call).
- **Durable state:** none new; `unspent_ap` stays 0.
- Smallest change and no invented spend rule, but it **defers half of Q6 A**, so it needs the owner's yes.

### C (not recommended): Q6 A literally, points with no spender

Medium+ bodies receive points; nothing spends them. Goblins, orcs and townspeople would **stop growing**, and points pile up forever. G8 would pass.

## 4. What moves

| Item | A | B |
|---|---|---|
| `tests/mechanic_scenarios/test_entity_role_level_up_branch_value_differential.py` (varies role) | vary species wits | rewrite: role changes nothing |
| `tests/unit/progression/test_progression_settings_in_data.py:154-180` (hero vs monster, same kind) | yes | yes |
| `tests/unit/progression/test_level_up_keeps_kind.py:40-46` | yes | yes |
| `tests/unit/progression/test_phase8_progression.py:12-35`, `test_rpg_advancement.py:139-193` | yes | yes |
| `tests/unit/quest/test_progression_lifecycle.py:39` (AP 5), `test_progression_regression.py:39` (AP 55) | yes | yes |
| `test_evolution.py`, `test_leveling.py`, `tests/integration/pipeline/test_recovery_gaps.py:104-180` | no (section 6) | no |
| `tests/unit/core/test_rpg_math.py::test_level_up_mechanics` (calls path B) | if path B stops levelling | same |
| `tests/integration/progression/test_allocate_ap_dormancy.py` (no body's AP ever falls) | yes, if the spend goes through `unspent_ap` | stays |
| `tests/architecture/name_switch_allowlist.yaml:318-323` (testing-planner removes) | yes | yes |
| `progression_settings.yaml` values and comments | new budget | comments |
| `docs/mechanics/01_entity_anatomy.md:139,156-164` | yes | yes |
| `docs/mechanics/attribute_progression_contract.md:25,44,58-63` | yes | yes |
| `docs/parity_ledger/progression.yaml` (AP grant ~:716, skill unlocks ~:940), DEV-004, PROG-01 evidence note | at milestone | at milestone |
| `registries/mechanisms.yaml` ~:1092 (rpg-planner), `src/content/matrix.py:622` text | yes | yes |

The list comes from text search and reading, not a test run, so more may move. SimQ scores and gate-world counts were not inspected.

## 5. Questions for rpg-designer and the owner

1. A, B or C? (Recommended: A.)
2. A only: points per level, and what a body's choice reads.
3. Do skills follow the wits band, or does every body learn them?
4. Path B: give it the shared function, or stop it levelling? Stopping it makes evolution's cap 100 the only one, while chapter 01 says 99 (`01_entity_anatomy.md:159`). Caps are out of this ticket's scope.

## 6. Follow-up: the four "check" test files (option A and option B)

Inspected, not run.

- `tests/unit/progression/test_evolution.py`: **no change under A or B.** Kinds `goblin_0` are not declared species, so they read below the band; the asserts are kind, level, gear and the absence of `entity_evolved`.
- `tests/unit/progression/test_leveling.py`: **no change.** Kind `monster` is undeclared; both tests assert the aptitude growth that both options keep.
- `tests/integration/pipeline/test_recovery_gaps.py`, both evolution triggers: **no change.** They assert only `kind_set is None` and level 10. (Kinds `hero` and `GOBLIN` are undeclared; role defaults to HERO.)
- `tests/unit/core/test_rpg_math.py`: the role choice changes nothing. `test_level_up_mechanics` calls `process_progression` (path B) and asserts 5 AP and `power_strike`, so it **changes if path B stops levelling**, under either option. The other tests there do not touch levelling gains.

Note for A: a test body whose kind is not a declared species (`hero`, `HERO`, `monster`) falls below the band. Tests that expect points must declare a species such as `human`.

## 7. Follow-up: can an inactive body hold an XP reward at apply?

**No producer can do it in a normal tick** (inspected; a reading of the code, not a run proof). So path B can stop levelling.

- **What makes a body inactive:** death (`src/systems/lifecycle_systems/lifecycle.py:227-231`), and a spawn with `initial_active=False` (`src/entities/archetype_factory.py:193-195`); the one spawner that sets it passes True (`src/worldassembly/entity_spawner.py:75`). `apply.py:160-182` can reactivate a never-dead spawn.
- **The death tick:** `lifecycle.active` is still True in `state` when phase `evolution` runs (lifecycle runs later), so path A handles that body and zeroes its reward.
- **Later ticks:** the only live `xp_gain` producer is a project quest reward (`src/engine/quests.py:258`), emitted only for a body with a quest progress update that tick (`quests.py:173-176`). Progress comes from the body's own actions (`combat_actions.py:79`, `aoe_actions.py:87`, `movement_actions.py:35`), and the scheduler never schedules an inactive body (`src/engine/scheduler.py:148`).
- **The other reward producer is dead code:** nothing in `src/` constructs a `QuestOpportunityRewardIntent` (`quest_opportunity_rewards.py:88`).
- **Not guarded:** neither the reward phase nor resource resolution checks `lifecycle.active`, so a new producer could reach path B's case. If B stops levelling, such XP would be dropped silently unless `RewardPatch` still adds it to `evolution_points`.

**Consequence of B stopping:** tests that level through `ApplyPath` with a `RewardUpdate` and no evolution pass would move (`test_rpg_advancement.py:139-193`, `test_progression_settings_in_data.py:157-165`, `test_rpg_math.py`). The level-99 cap row there goes with it.
