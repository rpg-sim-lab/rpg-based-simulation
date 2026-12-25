---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NEW-HOME-STORAGE-HAS-TWO-SIZES-SO-A-HEAVY-FIRST-DEPOSIT-LOSES-GOODS
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-NEW-HOME-STORAGE-HAS-TWO-SIZES-SO-A-HEAVY-FIRST-DEPOSIT-LOSES-GOODS

## Title
A home storage that does not exist yet is room-checked at one size and created at another

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 3; src <100; layers 2

## Request Summary
A body with no home storage yet is room-checked as 32 slots and weight 200 (the resolver and the home storage service), and the apply step creates the storage as 16 slots and weight 50. A first deposit heavier than 50 is accepted and the excess is dropped. Latent: nothing in the game calls the deposit. Found while fixing TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED.

## Scope
One source for the size of a new home storage, used by the room check and by the apply step.

## Out of Scope
Calling the deposit from the game.

## Acceptance Criteria
A first deposit that the room check accepts is stored whole; one that does not fit is refused.

## Related Tickets
- TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED

## Related Docs
- docs/engine/known_limitations.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/core/conservation.py, src/engine/apply_plan.py, src/town/home_storage.py

## Assumptions / Open Questions
- Which size is right (32/200 or 16/50) is for rpg-planner to decide. For the decision: the economic laws chapter and the conservation contract both state 32 slots and 200 kg.

## Durable state, lifecycle and clocks
Home storage is durable state; no new field.

## Problem
Two sizes for one new storage, so an accepted deposit can lose goods.

## Approach
Give both readers one source for the size.

## Revert Path
Revert the commit.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
