---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT
phase: done
date: 2026-12-01
tags: []
---

# TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT

## Title
Item 4 slice 0: species home_range content and a home position at placement, no reader

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Slice 0 of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (owner #715 7280814649, "Home ranges first"): land Item 6 stage R1's content field `species.home_range` (none, small, medium, large) and write `navigation.home_position` at placement for bodies of a kind whose range is not none, with no reader and `leash_radius` left at 0, so no decision moves. Designer rulings e6ec4317 and b5594205; plan at 1404b409b.

## Scope
1. `species.home_range` in the schema (vocabulary and load check), in `data/content/living/species.yaml` for every species, and in the kind-property gap check; no reader, no tiles table (that is R1).
2. Home position at placement: the classic compiler (the gate worlds' path) and the archetype-native spawn (`ArchetypeEntityFactory.build_entity`, which `build_risen` also uses). A newborn gets none (the mother's anchor copy is held, `_COPY_MOTHER_ANCHORS`). The generator's three spawn paths already write a home and a leash (8 to 10) and are not touched.
3. Tests: the content check, each path, a silent-ness test (every reader of `home_position` returns the same with the leash at 0, home set versus None). The equal-state-hash comparison on the gate worlds is a RESULT to run later.

## Out of Scope
- Any reader of the range, the tiles table, the leash retirement, RETURN_TO_RANGE (stage R1); starting knowledge and the places memory (slice 1 on).

## Acceptance Criteria
- Every species declares a home_range; a value outside the vocabulary is refused at load; the catalog fingerprint moves with it.
- A compiled or archetype-native body of a kind that keeps a home has home_position = its placement tile and leash_radius 0; a kind that keeps none, and a newborn, have home_position None.
- No decision reader changes its answer (leash 0): the silent-ness test.
- Result to run: the state hash on the gate worlds moves ONLY by `navigation.home_position` of the homed bodies (it is part of the canonical form already); any pin that moves is an owner ask.

## Related Tickets
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (the item; stays open for its slices)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (Item 6 stage R1), the item 4 plan (stored under the item's ticket)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (1404b409b)

## Related Code Areas
- src/content/schema.py, src/content/validator.py, src/content/home_range.py, data/content/living/species.yaml, src/worldbuilding/compiler.py, src/entities/archetype_factory.py

## Assumptions / Open Questions
- The per-species values beyond the kernel spec's generic ones (people none, pack and camp kinds medium, grazers large, spiders small) are mine: troll medium, slime and spirit small, undead and lizardfolk none; dragonkin is small (it guards a place: owner item 7 D, #1045 7332882672). To be confirmed by the designer.

## Durable state, lifecycle and clocks
`navigation.home_position` already exists and is in the canonical form (always emitted, value None until now); it is written once at placement, never moved, read by nothing while the leash is 0. No new field, no clock.

## Problem
At t0 no compiled body has a home: the compiler writes no home_position or leash; so Q3(a)'s second clause (a body with a home range starts knowing the food places inside it) gives nothing at world start.

## Approach
Content field plus the placement write, no reader (see the plan). Revert: remove the field and the two placement writes.

## Revert Path
Remove `home_range` from the schema, the data and the gap check, and the two `home_position` writes; no state migration.

## Implementation Notes
- 2026-12-01: built per the plan: `species.home_range` (none, small, medium, large) in the schema, the load check and the kind-property gap check (src/content/home_range.py, schema.py, validator.py), every species in data/content/living/species.yaml, and `navigation.home_position` = the placement tile in the classic compiler and the archetype-native build (compiler.py, archetype_factory.py); leash_radius stays 0, so no reader changes its answer.
- 2026-12-02: merged origin/main (8402940ff); the divergence number moved from the provisional 2.257 to 2.258 (2.257 is the ENTITY_ACT strip, #1044). Owner item 7 D (#1045 7332882672): dragonkin guards a place, so its home_range is small; the table is troll medium, slime, spirit and dragonkin small, spider small, wolf, goblin and orc medium, the grazer large, people, lizardfolk and undead none.
- 2026-12-02: two mechanism-registry pins moved for the one new file src/content/home_range.py, each an owner answer: scope_files 403 to 404 (#1045 7334148935) and unbound_files 276 to 277 (#1045 7335331972; unbound until Item 6 stage R1 binds it). The registry view was regenerated after the mechanisms.yaml line.
- 2026-12-02: the items 7+8 rule-text branch (rpg-m1-items-7-8-rule-text, 5105c62b8) is folded into this branch by the owner-ruled vehicle (b); docs and ticket/staging text only; its tickets stay open.
## Test Summary
Executed on the branch (lane A, own worktree, rpg-planner HOST GO; out in /mnt/data2/rpg-measure/slice0/): chain on head 74f1d261b: mypy rc 0; make code-health OK (3 new and 2 worse jscpd duplicate blocks, all report-only, none in a file this slice touched); tests/unit/content 370 passed; readers (tests/engine, tests/unit/engine, tests/integration/worldbuilding, unit entities, worldbuilding, worldassembly, core, world, integration entities, world, worldassembly, test_common_knowledge) 3775 passed, 3 skipped; tests/docs and tests/static 268 passed; the four mechanic_scenarios that cite mechanisms.yaml 8 passed; tests/architecture 262 passed; tests/tools and tests/unit/tools had four reds that were then owned: the scope pin (owner 7334148935), a resurrected closed ticket (the todos copy removed, b46e14d50), and two per-test timeouts (glossary: passed alone in 15 s; session_status: a host-only 60 s timeout, it walks every worktree of the host, passed in CI on #1046 and #1047). On b6d2cb7dc: tests/tools 6554 passed, tests/unit/tools 1454 passed and 1 failed (the unbound pin, owner 7335331972, then raised). The new test file is tests/unit/content/test_species_home_range.py (vocabulary, the table by relations, the refusal, the gap, the fingerprint, each path, the newborn, the compiled world, every reader silent at leash 0 with a leashed control).
Not run at close: the final tests/unit/tools and registry drift run on the pushed head (script and result go to rpg-planner and the PR body), and the G1 to G3 hash read (below).
## Files Changed
data/content/living/species.yaml; src/content/home_range.py (new), src/content/schema.py, src/content/validator.py, src/entities/archetype_factory.py, src/worldbuilding/compiler.py; tests/unit/content/test_species_home_range.py (new), tests/unit/tools/test_mechanism_registry_completeness_check.py (two pins); registries/mechanisms.yaml (one dated line), docs/brainstorm/mechanism_verification_view.md (regenerated), docs/guidelines/intentional_divergences.md (2.258); folded from the items 7+8 branch: docs/mechanics (01, 04, 07, regional_sovereignty), docs/plans/systemic_world/m1_kernel_spec_items_2_6.md, docs/world_rules (conflict-combat, identity, organizations, politics-authority) and the ticket and staging text of TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS.
## Completion Summary
Species now declare a `home_range` (divergence 2.258, Stabilized), and a body of a kind that keeps a home is placed with `navigation.home_position` = its placement tile; no reader uses either (leash stays 0), so no behaviour moves by reading.
Known gap: the state-hash read on the gate worlds (G1 to G3: the canonical state with `navigation.home_position` dropped equals BASE every compared tick; the homed bodies are exactly the bodies of the kinds that keep a home) is NOT run; it is its own job (own S9) after this PR is merged or in parallel, and the acceptance line "the state hash moves ONLY by home_position" rests on the silent-ness unit tests until then.
Known gap: a wolf spawned by the generator has home + leash 10 and a placed one home + leash 0 until stage R1; a population with no declared species gets its role label as kind and so keeps none; the home is the placement tile per body, while the spec says the camp or den position (stage R1 decides).
Known gap: the per-species values are first values in data, retunable: the designer's confirmation is on the plan; dragonkin small is the owner's (item 7 D).
Known gap: tests/tools/test_session_status.py::test_collect_runs_against_the_real_repository_without_failing timed out at 60 s on this host under lane runs (a host-only effect of 62 worktrees); not changed here; its owner gets a finding from rpg-planner.
Follow-ups: Item 6 stage R1 reads the range and binds src/content/home_range.py (the unbound pin then falls); item 4 slice 1.
Closed 2026-12-02; the PR number is recorded on #1045 when the lead opens it.
