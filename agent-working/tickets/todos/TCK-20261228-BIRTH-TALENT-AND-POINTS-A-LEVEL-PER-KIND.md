---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND

## Title
A body is born with a talent, and kinds grow at their own pace

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 120-250; layers 3

## Request Summary
Part 5a of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, T1 (#1093 8138986648, 8138898721).

## Scope
1. Five ranks as rows: common 600, promising 250, gifted 110, excellent 35, legendary 5 of 1,000; 0, 1, 2, 3, 5 extra points a level.
2. Points a level per kind; 12 where a row says nothing. Goblin and wolf 11, elf and orc 13, troll 15, dragonkin 20.
3. A child takes after one parent, the better one in 7 of 10; half the time at least that rank, else at most one lower; the better of that and its own roll. Legendary is only ever rolled.
4. The potential score is calculated for the page and the report; nothing stores it and no creature reads it.
5. The birth names the rank.

## Out of Scope
Birth traits (5b); what elders see in a child.

## Acceptance Criteria
- For results by kind in the daily report, the rank stands on the body row of the review record; an event name alone gives only one total (testing-planner, 2026-12-28).
- Two parents and three children: the ranks follow the family rule; same seed, same ranks.
- A higher rank of the same kind and level has placed more points; the kinds' own numbers hold.
- No decision reads the rank or the potential score.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (goes first)
- TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE (5a and 5b replace its attribute, aptitude and inheritance scope)
- TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES

## Related Docs
docs/plans/systemic_world/character_building_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the birth gift record; the level-up code; data/content/living/species.yaml

## Assumptions / Open Questions
None now.

## Durable state, lifecycle and clocks
The birth gift record: its six never-read multipliers go, the rank takes their place. Written once at birth. An old checkpoint loads as common.

## Problem
Every body of a kind has the same future.

## Approach
The roll has its own seeded sub-id from the world's seed and the body's number.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
