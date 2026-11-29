---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261128-TACTICAL-THREAT-RANGES-AND-COMBAT-READINESS-CONSTANTS-MOVE-TO-DATA
phase: open
date: 2026-11-28
tags: [combat]
---

# TCK-20261128-TACTICAL-THREAT-RANGES-AND-COMBAT-READINESS-CONSTANTS-MOVE-TO-DATA

## Title
THREAT_RANGE, ADJACENT_DISTANCE and the readiness constants (attack cost, default speed) move from src into data/.

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-28, SKIPPABLE per rpg-designer (PERC-02b rulings). Sim settings belong in data/: THREAT_RANGE (4.0) and ADJACENT_DISTANCE in src/engine/tactical_threat.py:38; the attack readiness cost (combat_actions.py:70) and DEFAULT readiness_speed (state.py:429), which PERC-02b's ENGAGEMENT_HOLD_TICKS validator reads.

## Scope
- Move them to a data file (loaded, validated), same values, hash-equal.

## Out of Scope
- Changing the values.

## Acceptance Criteria
- No hard-coded copy left; run hash equal; the ENGAGEMENT_HOLD_TICKS validator reads the data values.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
- overlap scan: none known.

## Related Docs
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/engine/tactical_threat.py, src/engine/domain/combat_actions.py, src/core/state.py

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- None.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
