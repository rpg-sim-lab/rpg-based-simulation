---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT
artifact_type: plan
tags: []
---

# Plan

Written by rpg-implementer, 2026-12-01 (after the first draft, before any run). Slice 0 of the item 4 plan (1404b409b, plan.md 114e9e57); owner #715 7280814649; designer e6ec4317, b5594205.
1. Content: SpeciesDefinition.home_range (none, small, medium, large; HOME_RANGE_BANDS), validator; data/content/living/species.yaml for all 14 species; `_missing_kind_properties` includes it.
2. src/content/home_range.py: `keeps_a_home(species_id)` over the warmed catalog.
3. Placement: compiler.py:785 (`.navigation(region_id=..., home_position=(x, y) if keeps_a_home(...))`), archetype_factory.build_entity (`.navigation(home_position=spawn.position ...)`). leash_radius stays 0; a newborn gets none.
4. Tests: tests/unit/content/test_species_home_range.py (vocabulary, table by relations, refusal at load, gap, fingerprint, keeps_a_home, native spawn both ways, newborn none, compiled world, silent-ness with a leashed control).
5. Docs: divergence 2.257 (Bug-free feature: Stabilized/Intentional), KNOW-05/ID data docs and the places doc line when slice 1 lands; no parity row (no behaviour).
Result to run later (host): the state hash on the three gate worlds s42 moves only by navigation.home_position of the homed bodies; the F1-F8 counts are unchanged for slice 0.
Revert: remove the field, the data, the gap line and the two placement writes.
