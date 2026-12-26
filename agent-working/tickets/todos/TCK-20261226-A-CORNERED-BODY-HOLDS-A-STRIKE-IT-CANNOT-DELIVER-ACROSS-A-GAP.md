---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CORNERED-BODY-HOLDS-A-STRIKE-IT-CANNOT-DELIVER-ACROSS-A-GAP
phase: open
date: 2026-12-26
tags: [combat, cognition]
---

# TCK-20261226-A-CORNERED-BODY-HOLDS-A-STRIKE-IT-CANNOT-DELIVER-ACROSS-A-GAP

## Title
Across water or a gap a cornered body holds a strike it cannot deliver and may stand there

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src 0-150; layers 1

## Request Summary
Found in review of TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING. By code reading only, not run and not observed: a tile such as water or a gap stops a step and not sight. A cornered body hit by an attacker across it gets the danger on its strike bid, cannot walk to the attacker, and may stand there. Before that change such a body fled if any flight point existed.

## Scope
Confirm with a kernel scene first. If confirmed, take to rpg-designer: whether a strike with no way to the target should still count as one that is possible.

## Out of Scope
Taking cover, slipping sideways.

## Acceptance Criteria
- [ ] A kernel scene shows what the body does across such a tile, with a control on open ground.
- [ ] If it stands, rpg-designer has ruled and the behaviour follows the ruling.

## Related Tickets
- TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/decision/decide.py
- src/engine/tactical.py

## Assumptions / Open Questions
- Inferred: a walk that cannot reach its target is not bounded here.

## Durable state, lifecycle and clocks
None known.

## Problem
A body may stand under fire holding a strike it cannot deliver.

## Approach
Scene first, then a ruling.

## Revert Path
Not applicable until a change exists.

## Implementation Notes
(not started)

## Test Summary
(not started)

## Files Changed
(not started)

## Completion Summary
(not started)
