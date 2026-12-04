---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA
artifact_type: investigation
tags: [progression, content]
---

# Investigation: the XP curve, the kill grants and the level-up gains move to data/

All facts are labelled **inspected**: I read the source on main 848448ed3 in the worktree /mnt/data2/rpg-wt/xpdata. Nothing has been run. Context scan: search_docs (01_entity_anatomy "Experience (XP) Curve" / "Level Up Rewards", attribute_progression_contract "Core Rules", mechanism_identity §8), then `graphify query` (LevelingService, EvolutionSystem, CatalogRepository, PerceptionFilterService).

## 1. The literals and their readers

| # | Value | Site | Readers |
|---|---|---|---|
| L1 | curve base 100, exponent 1.5: `int(100 * (level ** 1.5))` | src/progression/leveling.py:19 `get_xp_required` | leveling.py:38 `process_progression` (live through patches.py:752 `RewardPatch.apply`); evolution.py:56 `EvolutionSystem.evaluate` |
| L2 | XP needed when level <= 0: 100 | leveling.py:17-18 | same as L1 |
| L3 | kill-grant multiplier per victim level: MONSTER_KILL 10, HERO_KILL 20, NONE 0, HOSTILE_CREATURE 10 | src/engine/combat_rewards.py:37, :44, :53, :61 (the class constants) and :94 (the relation_projection literal) | combat.py:197, :284, :380 (`xp_gain = evolution_level * classification.xp_multiplier`); tests/unit/combat/test_combat_rewards.py |
| L4 | kill-transfer XP per victim level: × 10 | src/engine/combat.py:472 (primary target), :537 (splash victim) | the `ResourceTransferIntent(xp_reward=..., transfer_kind="KILL_REWARD")` |
| L5 | AP per level, leveling path: 5 | leveling.py:64 `_execute_level_up` | `process_progression` |
| L6 | skill unlocks {2: power_strike, 5: swift_reflexes, 10: fireball} | leveling.py:50-54 `get_unlocked_skills` | leveling.py:67; evolution.py:101 |
| L7 | AP per level, evolution HERO branch: 5 | evolution.py:96 `levels_gained * 5` | — |
| L8 | the bonus AP at every 5th level: +5 | evolution.py:99-100 (`lvl % 5 == 0` → `+= 5`) | — |
| L9 | non-HERO attribute gains per level × aptitude: vitality 5, strength 5, endurance 2 | evolution.py:109-111 | — |
| L10 | HP per level gained: +20 | evolution.py:114 `hp_delta + (20 * levels_gained)` | — |

The ticket names these sites. Its line numbers match main 848448ed3, except that the evolution block runs to :114, not :116.

**Outside scope, left as they are:**
- the gold multipliers 5/50/0/5 and `gold_delta = evolution_level * 5` at combat.py:478 and :543;
- the caps 99 (leveling.py:35) and 100 (evolution.py:55, :65);
- the well-rested ×1.5 (evolution.py:42);
- the `Tough +20` trait (leveling.py, outside the gains).

## 2. The pattern to follow

`src/content/perception_settings.py` (PERC 3a, #1020, 001ba6538) is the pattern:
- **The schema record:** `PerceptionSettingsDefinition(CatalogBaseDefinition)` in src/content/schema.py:500 has strict Field ranges.
- **The family spec:** `ContentFamilySpec(..., required=False)` sits in src/content/repository.py:159, with the dict attribute at :347 and the index maps at :683 and :731.
- **The content matrix entry:** src/content/matrix.py:560.
- **The data file:** data/content/perception/perception_settings.yaml holds one record.
- **The accessor:** `perception_settings(catalog=None)` reads `warmed_catalog()` and raises a `ValueError` subclass naming the file when the record is missing. It returns a frozen dataclass, keeps no module-level state and has no code default.

`warmed_catalog()` uses the provider that src/engine/behavior_consumers.py:121 installs. That provider is the engine's `CatalogRepository("data/content")`, loaded once; with no provider, it is a fallback catalog loaded once.

## 3. The catalog fingerprint (AC 6)

`CatalogRepository._compute_fingerprint` (repository.py:545) hashes every loaded file's records, so a new family file changes the fingerprint. I inspected three places it could matter:
- **Gate baselines:** tests/simulation_quality/rpg_gate/baselines/rpg_gate_v1.json and v2.json have no fingerprint key (grep "fingerprint" finds none). The gate runner code under tools/test_architecture/ has no fingerprint read either. **No gate baseline keys on it.**
- **Resolved world manifests:** these carry a `catalog_fingerprint` (for example data/worlds/frontier_living_world/resolved/provenance_manifest.json:5). The kernel reads it only to label the run manifest (kernel.py:333-366), and an explicit argument or the registries value wins over it. These manifests were last written by #1019. #1020 added a family without rewriting them, so they are already stale labels. I will not regenerate them.
- **Tests:** none pins a literal 64-hex fingerprint in the 10 tests that name provenance_manifest or catalog_fingerprint (grep, inspected).

I can report the old and new fingerprint values only after a HOST GO, because computing them loads the catalog.

## 4. Risks

- **R1: catalogs without the record.** A test or tool whose warmed catalog lacks the record will raise once it reaches L1-L10. The perception PR (#1020) touched 7 test files; I have not checked how many of those edits were fixtures and how many were its behaviour change. A mock repository is worse: getattr on a `MagicMock` gives a MagicMock, so `int()` on it reads 1 and a value would change silently. One example is tests/unit/engine/test_content_hotpath_guard.py, which sets `mock_repo.perception_settings` by hand. The accessor will check the record's type (`ProgressionSettingsDefinition`) so a mock raises instead of reading 1. Any test that then fails needs a fixture edit, and a fixture edit is a test change: **I stop and report it** (ticket: an expectation edit is an owner ask).
- **R2: the mechanism-registry pin.** tests/unit/tools/test_mechanism_registry_completeness_check.py pins `scope_files == 404`. A new src/content/progression_settings.py makes that 405, which is a pinned-number edit. Earlier new settings files took a "rpg-planner ruling" (for example 398 -> 399 for perception_settings.py). **This needs rpg-planner's ruling before code.** The alternative is to put the accessor in an existing file (src/progression/leveling.py), with no new src file and no pin change.
- **R3: the name-switch allowlist** (tests/architecture/name_switch_allowlist.yaml:354-370). It counts `EntityRole.MONSTER` and `EntityRole.HERO` in `CombatRewardClassificationService[_CLASSIFICATIONS]`, and `EntityRole.HERO` in `EvolutionSystem.evaluate`. The plan keeps each of those names once in the same symbols, so the counts are unchanged and no allowlist edit is needed (that file is testing-planner's).
- **R4: hot path.** `get_xp_required` runs inside the level loop of `EvolutionSystem.evaluate` for every entity update with XP. Reading the catalog on each call adds a dict lookup and a dataclass build per call. The plan reads the settings once per `evaluate` call and once per `process_progression` call, then passes them down. That is not an optimisation, only no new per-iteration cost.
- **R5: Mechanics Bible parity.** Values are unchanged, so no divergence entry is needed. The docs only change their "source" wording (AC 5).

## 5. Observed, not in scope

- **Two kill-XP paths.** A kill writes `xp_gain = level × classification.xp_multiplier` (combat.py:197/284/380, into the reward patch) and also a `KILL_REWARD` transfer with `xp_reward = level × 10` (combat.py:472/537). Whether both credit the killer in one kill is step 2's question. Here both stay as they are and read from data.
- **Shared values.** L5 and L7 are the same value (5) on two paths. L7 applies only to HERO, while the leveling path applies to everyone.
