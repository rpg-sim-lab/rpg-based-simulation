---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO

## Title
A kind's own blueprint lists whom it is hostile to by default

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 10; src 60-150; layers 2

## Request Summary
The owner's example of what belongs in data (#1093 8142474941). On 2026-12-28 he put it right after the milestone, as its own change (#1093 8142743587).

## Scope
1. Each of the 14 blueprints lists the kinds it is hostile to by default; the rows written pair by pair fold into it (12 of 66 pairs today, the rest neutral).
2. Faction rows still go first.
3. The code says only what hostile means and what follows from it.

## Out of Scope
Decision 47 (with a wild animal on either side, hunger and danger decide) stays as it is. Special cases of a single body or people. The guess from a faction's name belongs to TCK-20261225-SEVENTY-NINE-NAME-READS-STILL-DECIDE-BEHAVIOUR-AFTER-MILESTONE-ONE.

## Acceptance Criteria
- Changing one entry of a blueprint changes who fights whom, with no code change.
- The PR body lists every pair whose answer changes; a new people-on-people pair stops the change.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (must be finished first)

## Related Docs
docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the species relations data; src/engine/hostility.py

## Assumptions / Open Questions
The first lists come from rpg-designer.

## Durable state, lifecycle and clocks
N/A: content only, nothing stored on a body.

## Problem
No kind says itself whom it holds as an enemy, and most pairs are silently neutral.

## Approach
The present reader of the relations takes the lists; the pair rows go.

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
