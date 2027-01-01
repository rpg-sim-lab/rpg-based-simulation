---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE
phase: inprogress
date: 2027-01-01
tags: []
---

# TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE

## Title
Founders of a world carry the traits of their archetype

## Status
INPROGRESS

## Tier
standard

## Type
fix

## Priority
P1

## Route
R3

## Estimate
files 5; src <50; layers 2

## Request Summary
A creature placed when a world is compiled has none of the traits its archetype declares; one spawned later has them. So a mage that stood there from the start has no feeling for magic. This is step 0 of TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR, taken out as the first part of TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC, whose skills ask for these traits.

## Scope
1. A founder gets the traits of its population's profile, from the same source and by the same rule as its coin and items.
2. Fireball asks for a feeling for magic beside wits.

## Out of Scope
Random birth traits; a trait for a camp's creatures whose population has no profile; what a creature has already learned.

## Acceptance Criteria
- In a compiled world every founder's traits equal its profile's; a founder mage and a spawned mage of one archetype have the same traits.
- At the same level-up the mage learns Fireball and a farmer does not, in the real kernel, with a control.
- A population without a profile changes nothing.
- No trait id of the catalogue is a word another reader of a body's traits looks for.
- A saved body that knows Fireball keeps it.

## Related Tickets
- TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (the random birth traits stay there)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (done; what a skill requires exists since then)

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE/

## Related Code Areas
the making of a founder in world building; the skills data

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
Nothing new is stored: a founder's traits go into the trait set a body already has, once, when the world is compiled.

## Problem
A founder has none of the traits its archetype declares, while a body spawned later has them.

## Approach
The function that reads a population's profile for its coin and items hands its traits to the builder too.

## Revert Path
Revert the pull request; bodies compiled meanwhile keep their traits, which nothing else needs changed.

## Implementation Notes
- `src/worldbuilding/founder_content.py`: the one function that reads a population's profile hands its traits to the builder beside its coin and items. No profile, or an empty list, leaves the builder untouched. The spawner and the archetype factory are unchanged.
- `data/content/progression/skills.yaml`: Fireball also requires `{trait: magic_sensitive}`.
- Docs: chapter 01 (a founder's start; Fireball's requirement) and the same requirement line in `docs/mechanics/attribute_progression_contract.md`. Parity ledger and divergence note wait for the milestone (#1093 8024911069).
- Tests restated, because they stated the old rule (medium wits alone learns Fireball):
  - `test_skill_requirements.py::test_the_shipped_rows_require_what_the_table_says`: the row now lists the trait.
  - `test_learning_offered_skills.py::test_the_order_of_the_offers_does_not_matter`: the goblin is given the trait, so both offers are still ordered.
  - `test_learning_offered_skills.py::test_learnable_names_no_source_and_no_level`: the facts carry the trait; without it nothing is learnable.
- No pinned hash was recorded again: none failed in the runs below, and the hash rule's pin (version 9) did not move.

## Test Summary
- Red first, on the scene before the change (q1438): 1 failed, the founder mage had no traits.
- Unit folders progression, content, core, combat, entities, engine, tools, domains/campaigns, world, worldbuilding, worldassembly, and mypy on `founder_content.py` (q1440, `d88c3b62a2`): 9915 passed, 3 skipped; mypy passed.
- Integration content, world, domains and the combat legality matrix, the skill, magic and learning scenes, the power score arena and the shared runner check (q1441, `d88c3b62a2`): 380 passed.
- New: `tests/mechanic_scenarios/test_a_founder_mage_learns_fireball_and_a_farmer_does_not.py`, `tests/unit/worldbuilding/test_founders_carry_their_archetypes_traits.py`, and rows in the two restated files (Fireball with and without the trait, shared trait words, a saved body that keeps Fireball).
- Code health check: 0 new, 0 worse. Import contracts: 17 kept, 0 broken.
