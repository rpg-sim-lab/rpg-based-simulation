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
5. Docs: divergence 2.258 (Bug-free feature: Stabilized/Intentional), KNOW-05/ID data docs and the places doc line when slice 1 lands; no parity row (no behaviour).
Result to run later (host): the state hash on the three gate worlds s42 moves only by navigation.home_position of the homed bodies; the F1-F8 counts are unchanged for slice 0.
Revert: remove the field, the data, the gap line and the two placement writes.

## Designer ruling 32162754 (2026-12-01)
- Values: troll medium; slime and spirit small; the other 11 as written (people, lizardfolk, undead none; wolf, goblin, orc medium; spider small; dragonkin small, owner item 7 D #1045 7332882672 (it guards a place); small_plant_eater large). A generic test row: every species with drive territorial_predator keeps a home.
- Slice 1 must NOT read "has a home range" as `leash_radius > 0` (with leash 0 that is false for every placed body and the seed would be empty): its seed reads the kind's band (the tiles table) and `home_position`.
- No pack species gap: data/content/living/species.yaml is the only file declaring species (grep body_model: over data/ finds only it), and it declares home_range for all 14.
- Pre-registered hash read (gate worlds x s42, run later on the host): G1 the canonical state with navigation.home_position dropped from every body equals BASE every compared tick (HARD; first differing tick and path otherwise); G2 the bodies with a home_position BASE lacks = the bodies whose kind's range is not none, from placement and archetype spawn, newborns and risen 0; G3 leash_radius differs on 0 bodies. urban_political (only village and road archetypes) has no homed body: its state hash must NOT move (STOP if it does). A moved pin passes only if G1 to G3 hold for its world: one cause, one owner ask listing the pins; the catalog fingerprint pins are listed separately (content, not state).
