---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261117-A-BLOCKED-WALKER-HAS-NO-MEMORY-OF-ITS-DETOUR-HEADING
phase: open
date: 2026-11-17
tags: []
---

# TCK-20261117-A-BLOCKED-WALKER-HAS-NO-MEMORY-OF-ITS-DETOUR-HEADING

## Title
A subject blocked by an obstacle longer than one step has no memory of its detour heading

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
From the STALEMATE nav fix (TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK): its bounded give-up (N=2 way-rounds with no progress) hands a blocked subject back to the brain. A typed detour heading on NavigationComponent (cleared on arrival, progress or a replan) would let a blocked step slide one way along the obstacle (rpg-designer: a later quality item; it still needs the bound, since a heading can circle a closed obstacle).

Filed by rpg-planner during M1 Phase 1 (owner #715 6936893143: deeper issues found now are filed and fixed in Phase 3 unless they are hard errors). rpg-designer ruled the class.

## Scope
1. Count, after the STALEMATE fix lands, the give-ups by obstacle shape (entity vs terrain).
2. If they matter, add the typed heading with FIELD_RULES and fingerprint entries.

## Out of Scope
- Any change in Phase 1 unless it is found to be a hard error.

## Acceptance Criteria
- The give-up count by obstacle shape is reported.
- If built: the heading is typed state with a test, and the bounded give-up is kept.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- as named in the Request Summary

## Assumptions / Open Questions
- Line numbers are from the M1 Phase 1 branches on 2026-11-17; re-check before acting.

## Implementation Notes
- Possible case, cause not proved in the walking code (2026-12-24, trace for TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES, head b1750f2ce, frontier_marches seed 42, town hall at 15,31): on ticks 370 to 389 body 31 steps back and forth around 17,32 while the tile 15,30 beside the town hall is free and body 33 stands on 16,30. Guard 9 in the same run spends 301 of its 350 visit ticks 2 or 3 tiles from the town hall with a tile beside it free. Seen on base too: hero_guild_routing seed 42, c25326c88, merchant 12, 118 of 180 visit ticks, 0 at the town hall.
- Binding M1 rule: species reads via species_of(), label reads via occupation_of(); never read `kind`.

## Test Summary

## Files Changed

## Completion Summary
