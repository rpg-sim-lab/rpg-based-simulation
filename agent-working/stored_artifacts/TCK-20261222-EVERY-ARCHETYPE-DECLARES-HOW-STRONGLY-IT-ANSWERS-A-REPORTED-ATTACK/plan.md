---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK
artifact_type: plan
tags: [cognition]
---

# Implementation Plan — TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK

## Summary
Declare `defend_weight` on all 30 archetypes (values: design doc at 5b312307d, "Help for their own"), and add a small load refusal. Read from source only; nothing run. No investigation.md or test_plan.md exists. Base: main after PR #1394.

## Findings
**1. Coverage is exact.** `data/content/entities/entity_archetypes.yaml` has 30 ids: 6 declare the table's town values, 24 are the table's other rows. No extras, gaps or mismatches. `data/content/packs/{frontier_extended,swamp_border}_pack.yaml` only list ids.

**2. "Required" alone does not refuse.** `CatalogRepository.load_all()` is non-strict in `behavior_consumers._auto_init` and `warmed_catalog`: a record failing schema is recorded in `schema_errors` and DROPPED (`src/content/repository.py:515-521`). A missing value would silently remove the archetype. A code change is needed (step 2).

**3. Own side is already "own kind" for animals. No code change.** `side_defence._same_group`: same faction, and for `is_wild_creature` also same `species_of`; `on_own_side` never lets a non-wild body count a wild one, and returns False for two wild bodies outside that group. Wild = body with a diet and a `wild` faction: wolf, spider, troll, plant eater. So a wolf stands up for wolves only (not spider, troll or plant eater).
- Cross-faction help needs a catalogue row, holder to victim, `hostility: none` with trust: `high` = 0.8, lower = 0.3 (`danger_reports._relation`). `goblin_warband`, `bandit_company`, `orc_clan`, `moon_cult`, `dragon_cult`, `undead_remnants` have no such row toward another people: own faction only. `hero_guild` has no rows at all. The weight still works inside one faction, so it is idle only where the world holds no second body of that faction.
- The ticket's Out of Scope and Bible ch04 section 14 are stale or partial: `town_council` to `forest_wardens` rows DO exist (`allied_protector_kinship`).

**4. Every kind can report and hear.** `BodyModelDefinition.cries_out` defaults True and no body model overrides it; `DangerReportPhase` reads no kind or role. With `cry_noise_level` very_high and the gate's numbers (arithmetic), hearing reach is: low (spider) 8 tiles, medium 16, medium_high (goblin) 18, high (wolf) 19.
**The weight never affects:**
- bodies with no `archetype_id`. Only `compiler.py:171`, `entity_spawner.py:152` and `archetype_factory.py:113` write it: `WorldGenerator.spawn_monster` / `spawn_hero` / `spawn_goblin` / `spawn_magical_demonic_entity` do not, so calamity, boss and territory-replenishment monsters stay at 0; so do the `pop_*` and `trading_pop_0` populations in compiled worlds;
- newborns, until PR #1396 (which also zeroes CHILD);
- `cave_spider`, `swamp_troll`, `wild_small_plant_eater` (0.0 by the table).
Not placed in any committed `compile_context.json`: `bandit_cutpurse`, `dragon_cult_champion`, `forest_druid`, `arcane_mage`, `moon_cult_sorcerer`, `dwarven_hunter`, `swamp_troll`, `town_healer`, `adventurer_hero`; `orc_warchief` only in a scenario world.

**5. Score reach.** score = M x w x (1 - 0.025 d) x relation x can-win, where M = (40 + 40 bravery + 20 stamina share) x (1 + 0.5 bravery) (`_engage_base`, `PersonalityService`; same formula in #1394's `engage_motive`). M is 40..150, about 100 for bravery 0.5 at full stamina. Floor: `TIER5_WINNER_UTILITY_FLOOR` 20.
- Never wins at any M: w <= 0.133, so 0.0 and 0.1 (workers, merchants, healers). The Bible's "0.1 peaks at 10" omits the personality factor (it is 15).
- Farthest winning distance at M=100, same faction, can win: 0.3 = 13 tiles; 0.4 and up = whole hearing range.
- Attacker judged unbeatable (x0.5): 0.3 never, 0.4 adjacent only, 0.5 = 8, 0.6 = 13, 0.7 = 17, 0.8 and up = all.
- A weak body (M=40): 0.3 and 0.4 never, 0.5 at 0 tiles only, 0.6 = 6, 0.8 = 15.
- Across factions: trust 0.3 rows need w >= 0.67; trust high (0.8) rows need w >= 0.25 (at d=0, M=100).
- The floor only admits: the answer must still win the ordinary project switch. #1394 adds: a source in view must pass `still_worth_engaging`, whatever the weight.

## Steps
### Step 1 — data
**Files:** `data/content/entities/entity_archetypes.yaml`. **Change:** add `defend_weight` to the 24 records, 0.0 written out. Town values untouched.
**Verify:** new test in `tests/unit/content/test_danger_settings.py`: the loaded id-to-weight map equals the full table (30 entries).

### Step 2 — refuse a missing value
**Files:** `src/content/schema.py:423`, `src/content/repository.py`. **Change:** `defend_weight: float = Field(..., ge=0.0, le=1.0, ...)`; in `_schema_error_text` (line 190), raise a typed error naming the id when `family == "entities.entity_archetypes"` and `item.get("defend_weight") is None`, following the `SenseProfileError` precedent.
**Fixtures that then break (add `defend_weight: 0.0`):** `tests/integration/content/test_a_kind_declared_only_in_content_perceives_eats_and_fights.py:63`, `tests/unit/core/test_catalog_fallback.py:47`, `tests/unit/core/test_registry_bridge.py:185,196`, `tests/unit/content/test_layered_catalog.py:24,224`. No Python constructor in `src/`; other tests write empty lists or copy the real file.
**Verify:** a temp catalog without the field raises on `load_all()`; with 0.0 it loads.
**Do NOT touch:** `_defend_weight`'s 0.0 for a body with no archetype; other fields' non-strict behaviour.

### Step 3 — scenario
**Files:** new `tests/mechanic_scenarios/test_a_raider_answers_for_its_own.py`. A `goblin_raider` about 12 tiles (out of sight, inside hearing) from a same-faction victim hit by a guard adopts the report objective (`is_report_objective`). Control: same scene with that archetype replaced by `model_copy(update={"defend_weight": 0.0})` via `monkeypatch.setitem` on `get_catalog().entity_archetypes`; no answer. Pin bravery and stamina.
**Re-run, may move (wolves and bandits gain a weight):** `test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`, `test_an_answered_cry_is_kept_when_the_report_list_is_full.py` (its docstring "every archetype that declares a defend_weight is human" becomes false), `test_town_answers_an_attack.py`, `tests/unit/engine/test_danger_reports.py`. A changed outcome is reported, not tuned away.

### Step 4 — docs
Bible ch04 section 14: replace the "0.1 peaks at 10", "no relationship row" and "Only ... have a weight" limits; add the spawn-path limit (finding 4). New entry in `docs/guidelines/intentional_divergences.md` (amends 2.288's "no defend_weight never answers"). Parity ledger STRAT-380 at the milestone. PR #1396 edits the same section: expect a merge conflict.

### Step 5 — measure, for the merge ask
Paired arms (base = main with #1394; treatment = this branch), same worlds and seeds: `frontier_marches`, `frontier_extended`, `frontier_living_world`; host slot from rpg-planner. Offline replay read (no `src/` change), per faction AND archetype: bodies placed, reports held, answers (distinct holder + objective target starting `danger:`, per `report_target_id`), deaths, and an "unarchetyped" row. The table of values goes in the ask. State which archetypes had no body.

**Digests:** the catalog fingerprint changes for every world (`_compute_fingerprint` hashes raw records). State hashes move only where a newly weighted body acts on a report. A search for pinned hex literals found no world golden; not verified by running.
**Revert:** revert the PR; the 24 return to 0 and the field to optional.

## Scope Guards
No relationship rows, scoring, report record, `danger_settings.yaml`, spawn paths or newborn work. Not in the same daily run as the intruder rule. Own PR, after #1394.

## Dependency Map
1 before 2; 3 and 4 after 1; 5 last. #1396 is independent (its stage factor multiplies these values).

## Acceptance Criteria Map
| AC | Step | Proof |
|---|---|---|
| Owner accepted the values | before code | design doc "owner, answer 2"; cite the comment id in the ticket |
| Every archetype declares; load refuses a missing one | 1, 2 | table test, refusal test |
| Raider answers own faction; control 0 does not | 3 | scenario |
| Effect on town and raider deaths disclosed | 5 | measurement table |

## Anti-Drift Notes
Do not raise a value to make a scenario pass. Do not add `archetype_id` to spawner paths here.

## Unresolved Questions (rpg-planner)
1. Runtime-spawned monsters never answer (no `archetype_id`). Accept and disclose, or file a ticket?
2. Is the typed load refusal (2 src files) accepted? Without it "refused at load" is not true.
3. "0.3 comes only from close by" is 13 tiles for a typical body; "base 60 to 80" omits the personality factor. Keep the values as is?
4. Nine archetypes are in no committed world: is unmeasured acceptable for them?
