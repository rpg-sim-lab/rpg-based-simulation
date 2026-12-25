---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN

## Title
A body born in the world gets its kind's archetype, so that it helps its own

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 4; src 1-50; layers 1

## Request Summary
Found by rpg-designer, checked by rpg-planner on 2026-12-25 in the source (read, not run). A newborn's body is built from its species' `newborn_archetype`, but the archetype's id is not written on it (`_newborn_properties` copies the mother's faction and population keys and the profile ids only). The answer to a reported attack reads `defend_weight` through that id and gives 0 without one. Nothing sets the id later. So every body born in the world never helps its own, its whole life. The same gap makes a grown raider's child a citizen (TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN).

## Scope
1. A newborn carries the id of its species' newborn archetype, the one its body is built from. Not the mother's: hers holds her job (a guard's child is not a guard).
2. The plan lists every runtime reader of the archetype id and what changes for a newborn. Read so far: the newborn role at a birth, the answer to an attack, the quest victim count.
3. No job, gear, role or occupation comes with it (births rulings v2.2 D3 stand).
4. rpg-designer rules before code whether a body at life stage CHILD answers a call for help. Today's town children never do.
5. If the grown raider's child then gets the right role, close the older ticket with this one; its "typed membership" idea stays there otherwise.

## Out of Scope
- The help values per archetype (TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK); this lands before them.
- Parents' care (TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG).

## Acceptance Criteria
- [ ] Real kernel, two kinds (a townsperson and a wolf or goblin): a grown body that was born in the run answers an attack on its own as a compiled body of its kind does; control: the id taken off, it does not.
- [ ] A newborn's role, occupation, gear, inventory and gold are as before.
- [ ] A saved world whose newborns carry no id loads and behaves as before.
- [ ] Two generations: a grown raider's child has the raider's role.

## Related Tickets
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
- TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK
- TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG
- TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES

## Related Docs
- docs/mechanics/05_world_evolution.md (births)

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/entities/archetype_factory.py, src/world/births.py, src/engine/danger_reports.py

## Assumptions / Open Questions
- Scope 4.

## Durable state, lifecycle and clocks
One existing key on the body, written once at birth. No new field.

## Problem
See Request Summary.

## Approach
Write the id where the other birth facts are written.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
