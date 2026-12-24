---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261223-ANIMALS-ARE-A-POPULATED-FACTION-THE-RELATIONS-COVERAGE-TEST-DOES-NOT-COUNT
phase: open
date: 2026-12-23
tags: [faction, ecology, testing]
---

# TCK-20261223-ANIMALS-ARE-A-POPULATED-FACTION-THE-RELATIONS-COVERAGE-TEST-DOES-NOT-COUNT

## Title
Should `wild_fauna` have faction relationship rows, or is it left out because animals judge others by something other than faction?

## Status
OPEN (open question to rpg-designer; filed by rpg-implementer-ubuntu-3 on rpg-planner-ubuntu's ruling in stage 8d, 2026-12-23; not dispatched)

## Tier
standard

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 3; src none; layers 1

## Request Summary
`tests/unit/content/test_faction_relationships_coverage.py` asks that half of the pairs of populated factions have a relationship row. Its list of populated factions is written by hand and is wrong: `wild_fauna` is populated in 9 worlds (through `wolf_den_near_forest`) and is not in it. It has been so since #536 (2026-10-13). `wild_fauna` has no row with any listed faction.

| list | pairs with a row | share |
|---|---|---|
| as stage 8d leaves it, 11 factions | 31 of 55 | 56.4% |
| the same with `wild_fauna`, 12 factions | 31 of 66 | 47.0% |

**What the code reads for animals today** (by reading at 5ed69a450, nothing was run):
- `data/content/social/factions.yaml` declares the omission: "No faction verdict toward anyone" (decision 45). Alignment `wild`.
- `faction_hostile` (`src/engine/body_verdicts.py`, `_rated_hostile`) returns False when either body is a wild creature (`is_wild_creature`: a body with a diet, in a faction of the wild alignment). No row is read (decision 47).
- `relation` (`src/engine/hostility.py`) then goes to the appraisal: prey, threatening, wary or none, from diet, size, power and hunger.
- `attack_allowed` (same file) drops the faction verdict for such a pair. Permission rests on predation or a recent hit.
- CONFLICT-03 (`docs/world_rules/capability-progression/conflict-combat.md`) says the same for every animal of a wild faction.
- Three callers read the faction semantics without that wild-creature test, so a row could change them even though it cannot change who an animal attacks:
  - `src/engine/combat_rewards.py`, the reward class of a kill. With no row and no perspective, `is_hostile_compat` falls back to alignment, where an invader faction is hostile to every other alignment, `wild` included.
  - `src/world/region_threat_classifier.py`, the label of a region from the factions living in it.
  - `src/engine/quests.py`, a kill quest that asks for a relation label.
- `wild_beast_pack` has the same alignment, and it does have rows and a perspective.

So a stated exclusion looks like what the accepted rules already say. That is the filer's reading, not a ruling.

## Scope
- rpg-designer's answer: rows, or a stated exclusion. The same answer says why `wild_beast_pack` has rows.
- Then either the rows, or the exclusion written in the test.
- The list of populated factions is derived from the modules' populations, not written by hand, so it cannot go stale again.

## Out of Scope
- Stage 8d, which only removes `hero_guild` from the list.
- How animals judge others.

## Acceptance Criteria
1. The populated factions in the test come from content; adding a module with a new faction's population changes the count without a test edit.
2. A populated faction left out of the count is left out by a stated rule, not by omission.
3. The share the test asks for is met on that basis, with no row added only to reach it.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL
- TCK-20261009-GENERIC-PLANT-EATER-ARCHETYPES-GRAZE-AND-FLEE-DECISIONS-45-50
- TCK-20260704-SIMQ-CORPUS-FACTION-RELATIONSHIPS

## Related Docs
- docs/world_rules/capability-progression/conflict-combat.md (CONFLICT-03)
- docs/guidelines/intentional_divergences.md (2.107)

## Related Stored Artifacts

## Related Code Areas
- tests/unit/content/test_faction_relationships_coverage.py
- data/content/social/factions.yaml
- data/content/social/faction_relationships.yaml
- src/engine/body_verdicts.py
- src/engine/hostility.py

## Assumptions / Open Questions
- Rows or a stated exclusion? For rpg-designer.

## Durable state, lifecycle and clocks
No durable state.

## Problem
A coverage test counts a hand-written list that misses a faction living in 9 worlds.

## Approach
Settle whether animals belong in the count, then derive the list from content.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
