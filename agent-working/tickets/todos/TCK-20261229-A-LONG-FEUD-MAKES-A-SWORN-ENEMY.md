---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-A-LONG-FEUD-MAKES-A-SWORN-ENEMY
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-LONG-FEUD-MAKES-A-SWORN-ENEMY

## Title
A long feud makes a sworn enemy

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
files 8; src 20-60; layers 2

## Request Summary
Chapter 07 says that a grudge of 3.0 makes a sworn enemy, and four decisions read the mark, but no live code ever writes it. Found while planning the card per creature.

## Scope
1. When an update raises a grudge to the limit or above, the card is marked and stays marked.
2. The limit is a data row in the card settings.
3. The unused promotion function goes.
4. A record of the moment: its event, or the fact that already shows it.

## Out of Scope
Fading, great moments, any change of a grudge amount, ending a feud.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more: after enough blows the enemy is sworn and is chosen over an equal other enemy; the control below the limit chooses as before.
- The mark survives a full store of cards.
- No person-on-person fight starts from the mark alone.
- The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS (goes first)

## Related Docs
docs/mechanics/07_social_political_dynamics.md section 3; docs/plans/systemic_world/memory_foundation_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/systems/social_systems/{relationships,memory}.py; the four readers named in the plan of the card.

## Assumptions / Open Questions
How often a grudge reaches 3.0 in the daily worlds is measured in the before run of the card.

## Durable state, lifecycle and clocks
One mark on the card, set once, gone with the card.

## Problem
The mark has readers and no writer, so a feud never becomes personal.

## Approach
Write the mark where the grudge is written.

## Revert Path
Revert the PR.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
