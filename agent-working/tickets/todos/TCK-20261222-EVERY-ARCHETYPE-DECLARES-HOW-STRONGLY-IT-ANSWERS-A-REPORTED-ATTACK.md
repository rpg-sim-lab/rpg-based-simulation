---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK
phase: open
date: 2026-12-22
tags: [cognition]
---

# TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK

## Title
Every archetype declares how strongly it answers a reported attack

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 5; src 0-50; layers 1

## Request Summary
Filed by rpg-planner on rpg-designer's ruling T3 (2026-12-22). Town defence step A (TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT) gives `defend_weight` to six town and hero archetypes. Every other archetype has 0, so mages, rangers, druids, dwarven hunters, bandits, goblins, orcs and lizardfolk never help their own. That is a scope limit of step A, not a rule that only the town defends itself (kinds are equal, only properties differ: #715 7074277591).

## Scope
- Give every archetype in `data/content/entities/entity_archetypes.yaml` a declared `defend_weight`; values from rpg-designer.
- Measure it alone, after step A has landed: answers and deaths per faction and archetype.

## Out of Scope
- New relationship rows (town_council has none to forest_wardens, arcane_circle, dwarven_mine_clan or spirit_court; hero_guild none to arcane_circle or dwarven_mine_clan). That is separate content work.
- Any change to the scoring or to the report record.

## Acceptance Criteria
- [ ] The owner has accepted the values. They make raiders reinforce each other, so this is an owner ask via the lead before any code.
- [ ] Every archetype declares a weight, and a load check or test refuses a missing one.
- [ ] A scenario shows a raider answering an attack on its own faction; a control with weight 0 does not.
- [ ] The measured effect on town and raider deaths is disclosed.

## Related Tickets
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts

## Related Code Areas
- data/content/entities/entity_archetypes.yaml
- src/content/schema.py

## Assumptions / Open Questions
- By arithmetic against the winner floor of 20 (nothing was run), weight 0.1 peaks at a score of 10, so workers, merchants and healers never answer. The designer decides whether that stays.

## Durable state, lifecycle and clocks
No new state: one data field per archetype.

## Problem
Only the town and the hero guild defend their own; raiders and the other peoples never do.

## Approach
Data only: declare the weight on every archetype and measure it alone.

## Revert Path
Revert the PR; the undeclared archetypes go back to 0.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Ruling 2026-12-25
Raiders, goblins and the other kinds rush to help their own as townspeople do; how strongly is a value per kind in data. (Owner, #1093 8067514804.)
