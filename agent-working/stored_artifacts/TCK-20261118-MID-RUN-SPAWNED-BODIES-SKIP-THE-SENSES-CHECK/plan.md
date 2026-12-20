---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK
artifact_type: plan
phase: inprogress
date: 2026-12-20
tags: []
---

# plan for TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK

Ruling B and GO from rpg-planner 2026-12-20.

## Which check the spawn paths use (ruled: B)
- **A, strict** (`require_species_sense_profile`): refuses unknown kinds too. It raises in existing tests that spawn goblin_warrior, orc_warrior, bear, golem and similar as species (`test_spawn_monster_catalog_faction.py`, creature territory, guild scorer and others), against "no existing expectation changes". It would also need an exemption for the two non-species kinds.
- **B, recommended** (`species_builder`, i.e. `refuse_unprofiled_known_species`): refuses a content species with no usable profile and passes an unknown kind with baseline senses and DEBUG (divergence 2.210 item 3, the sibling ticket's rule). No ERROR can follow from an unknown kind, so the logging_errors bar is covered. The AC line "refuses an unprofiled species" then needs the words "a species in content".

## Steps (option B)
1. `generator.py`: all four `spawn_*` start from `species_builder(entity_id, species, "EntityGenerator.<method>")`. RNG draws and ids are unchanged.
2. `content/repository.py`: at load, every species resolves its sense profile (today only breeding species do). This covers every species a spawner can name, needs no kind list in content and adds no layering move.
3. Source scan: remove the `generator.py` allowlist row, so a direct `V2EntityBuilder(` there fails again.
4. Docs: Bible ch. 04 and divergence 2.210 path list gain mid-run spawners; STRAT-352 evidence; drop the known_limitations section 1.3 line. Refresh the ticket text.

## (c) Files
`src/systems/world_systems/generator.py`, `src/content/repository.py`, tests, docs. **None of** `content/schema.py`, `core/state.py`, `engine/apply.py` or a checkpoint file.

- Kernel warmup swallows content errors as a WARNING (`kernel.py:311-315`), so the refusal before tick 0 relies on the compile path loading the catalog. To confirm in the implementation test.

## (d) For rpg-designer
The premise does not hold: these are faction-map labels, not species, and no camp or caller spawns them. Recommended: (iii) leave the rows as they are; nothing is refused and no check is loosened. (i) and (ii) costs are in investigation.md.

## Effect
Expected no behaviour change in gate worlds: the flags are OFF and every content species has a profile. Kit should show EQUAL hashes. Cost: one dict lookup per spawn.
