---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-KINDS-MIND-COMES-FROM-ITS-SPECIES-DATA
artifact_type: plan
tags: [cognition]
date: 2026-12-27
---

# Implementation Plan — TCK-20261227-A-KINDS-MIND-COMES-FROM-ITS-SPECIES-DATA

## Summary
A table in data turns the species words into points, and one helper sets intelligence, wisdom and perception wherever a body of a species is built. One sitting of 90 minutes, two marked steps. It changes no limit in play until TCK-20261027 connects the capacity formula (Unresolved 1).

Line numbers are of commit a702cf33b.

## The numbers
**Points:** very_low 2, low 3, low_medium 4, medium_low 5, medium 6, medium_high 8, high 10. The range is 2 to 10 on purpose: outside it the adventure scorer misreads curiosity (`scoring.py:140-147`).

**Wisdom gets its own word per species.** The last four columns are the formula's result, not a limit in play. Places are rested / above 40 / above 70 hunger or sleep debt.

| Kind | INT, WIS (new word), PER | Places | Leads | Concerns | Detours | Fireball adds |
|---|---|---|---|---|---|---|
| any, today | 5, 5, 5 | 2/1/1 | 5 | 4 | 2 | 9 |
| human | 8, 6 medium, 6 | 2/1/1 | 6 | 4 | 3 | 14 |
| elf | 10, 10 high, 10 | 3/2/1 | 7 | 5 | 3 | 18 |
| dwarf | 6, 8 medium_high, 6 | 2/1/1 | 6 | 5 | 3 | 10 |
| goblin, orc | 5, 5 medium_low, 6 | 2/1/1 | 6 | 4 | 2 | 9 |
| lizardfolk | 6, 6 medium, 6 | 2/1/1 | 6 | 4 | 3 | 10 |
| dragonkin | 10, 8 medium_high, 10 | 2/1/1 | 7 | 5 | 3 | 18 |
| spirit | 8, 8 medium_high, 10 | 2/1/1 | 7 | 5 | 3 | 14 |
| undead | 4, 3 low, 6 | 1/1/1 | 6 | 3 | 2 | 7 |
| wolf | 3, 4 low_medium, 10 | 1/1/1 | 7 | 4 | 2 | 5 |
| small_plant_eater | 3, 3 low, 10 | 1/1/1 | 7 | 3 | 2 | 5 |
| spider | 2, 2 very_low, 8 | 1/1/1 | 6 | 3 | 2 | 3 |
| troll | 3, 2 very_low, 4 | 1/1/1 | 5 | 3 | 2 | 5 |
| slime | 2, 2 very_low, 3 | 1/1/1 | 5 | 3 | 2 | 3 |

## Steps

### Step 0 — count first, change nothing
**Files:** a throwaway script in the scratchpad, not committed. It imports `src`, so it needs a host slot.
**Change:** Compile `frontier_living_world` and `crowded_frontier`, seed 42. Per kind print the number of bodies, the smallest and largest intelligence, wisdom and perception, the stored places, leads and concerns, and what `derive_profile` would give. Put the table in the ticket.
**Expect:** 5, 5, 5 and 3, 8, 5 for every body.
**Stop and report if:** any body differs from 5 in one of the three, or any stored limit differs from the default. Either means a build path that this plan missed.

### Step 1 — the words, the table and the load check
**Files:** `data/content/foundation/attributes.yaml`, `data/content/living/species.yaml`, new `data/content/living/attribute_words.yaml`, `src/content/settings_schema.py`, `src/content/repository.py`, `src/content/matrix_settings.py`, new `src/content/species_mind.py`
**Change:**
- Add a `wisdom` attribute row, the 14 wisdom words, and the one-record table `points: {word: number}`. The schema accepts whole numbers from 2 to 10 only.
- Register the family `living.attribute_words` beside `living.own_land` in `repository.py`, with its index and its matrix row.
- `species_mind.py`: `SpeciesMindError`, `species_mind(species_id, catalog=None)` (the three values; None for a kind with no species row) and `check_species_minds(repo)`. Call the check from `check_species_declarations` (`repository.py:290`). It raises, naming species, attribute and file, for a missing word, a word not in the table, or a missing table when there are species.

**Do NOT touch:** the other words, `wits`, `intelligence_tier`, `attribute_bias`.
**Verify:** `tests/unit/content`. Two fixtures in `test_layered_catalog.py` (:120, :194) write their own species and need the words and the table.

### Step 2 — every build path
**Files:** `src/content/species_mind.py`, `src/worldbuilding/founder_content.py`, `src/entities/archetype_factory.py`, `src/worldassembly/entity_spawner.py`, `src/entities/checked_builder.py`
**Change:** Add `with_species_mind(builder, species_id)`: sets the three through `builder.attributes(...)`, or returns the builder unchanged for a kind with no species row. Call it before `build()` in `with_declared_content` (:23; no declared species: unchanged), `build_entity` (:160), `build_newborn` (:220), `_spawn_legacy_guard` (:145) and `species_builder` (:17). Risen bodies, generator spawns and campaign survivors come through these.
**Do NOT touch:** `V2EntityBuilder`, `compiler.py`, `survivor_rebuild.py` (its carried values are set later and win).
**Verify:** the unit rows, the site scan and the scene of `test_plan.md`.

### Step 3 — documents
Ch01 (attributes: where the three come from), `docs/core/attributes_and_classes.md` (a limits line: XP, MATK and vision effects are not in the code), `docs/mechanics/content_usage_matrix.md`, `docs/guidelines/intentional_divergences.md` entry **2.317** (Intentional Gameplay Change), and `registries/mechanisms.yaml` if the completeness check asks. Ledger: at the milestone. Run `make knowledge-index-update`.

## Scope Guards
The capacity formula and its caller, agility and readiness (TCK-20261128), spread within a kind (slice 9), the curiosity rule in `scoring.py`, damage formulas.

## Dependency Map
0, then 1, then 2, then 3. After ticket A. No code is shared with A.

## Acceptance Criteria Map
| Criterion | Step | Test |
|---|---|---|
| Different words, different intelligence; missing word fails at load | 1, 2 | compile and load rows |
| Wolf, slime and elf have different limits | 2 | `derive_profile` rows only; not in play (Unresolved 1) |
| The cleverer kind holds more projects, real kernel | **not met here** | moves to TCK-20261027 (Unresolved 1) |
| Magic damage listed | 2 | table above; the scene |
| Old checkpoints restore unchanged | none needed | a checkpoint row: stored values win |

## Anti-Drift Notes
- All compiled states and run hashes move, because attributes are in the canonical state. Re-measure a sample of simulation-quality anchors before the pull request is ready.
- `Watch: an elf's fireball hits harder than an undead's of equal attack. Wrong if: a villager's plain blows, health or level pace change.`
- **Design fit:** no new field or record. The table and helper are the one seam, and slice 9 and the agility ticket use it too.

## Unresolved Questions (for rpg-planner)
1. **The limits are not connected.** Recommended: keep this ticket to the attributes, move criterion 2 to TCK-20261027 Part 2, and do that next (A, B, then that). Connecting them takes every body from 3 places to 2 or fewer, and from 8 leads to 5-7, so it needs its own measurement and probably an owner notice. The other way, connecting them inside B, breaks that ticket's "count first" rule and the one-sitting size.
2. **The points and the 14 wisdom words** are my proposal: a design choice, not a reading.

## Planner's rulings, 2026-12-27
Accepted. The order is held quest, minds per kind, then part 2 of TCK-20261027 (connecting the formula, with its own count and an owner notice), all before slice 6. The criterion on holding more projects moved to that part 2. The control with the exemption switched off, the 2 to 10 point range and the proposed words are confirmed; the line numbers are re-read at the start.
