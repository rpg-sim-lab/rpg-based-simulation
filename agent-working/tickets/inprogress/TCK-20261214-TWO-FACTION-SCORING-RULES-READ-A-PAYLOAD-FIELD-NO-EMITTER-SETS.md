---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS
phase: inprogress
date: 2026-12-14
tags: []
---

# TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS

## Title
FACTION's tension_active and all_factions_neutral rules read payload fields no emitter sets

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 4; src 30-60; layers 2

## Request Summary
`FactionScorer` scores `faction_tension_delta` only when the payload has `threshold_crossed` (rule `tension_active`, +2) or `all_neutral` (rule `all_factions_neutral`, -25). `FactionShaper` sends only `faction_id` and `delta`, and nothing else in `src/` sets either field, so both rules can never score. `tension_oscillation` counts its own tag, so it can never start either. Found while tracing TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE.

## Scope
- `tension_active` only (rpg-planner, 2026-12-14): `FactionShaper` and the rollback extractor set `threshold_crossed` when prior tension_level <= T < new, with T the constant the DEFEND_BORDER check reads. The scorer is unchanged.
- `all_factions_neutral` and `tension_oscillation` stay dead: one limits line each in docs/simulation_quality, citing their design ticket.
- A test that reproduces the dead rule first, using the payload the shaper really emits.
- Re-measure the FACTION keys (the fix moves FACTION record counts).
- A re-anchor of the held keys follows this and the combat ticket (owner ruling #1093 7690021739); that re-anchor is not part of this ticket.

## Out of Scope
- The `min_events` = 3 rule (TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS).
- Faction balance; the held-rows re-anchor itself.

## Acceptance Criteria
- A reproducing test fails before the fix and passes after.
- The PR names its SimQ coverage, with the re-measured FACTION keys.
- Parity ledger and contract updated if rule meaning changes.

## Related Tickets
- TCK-20261214-FACTION-TENSION-ONLY-RISES-SO-WHOLE-RUN-NEUTRALITY-AND-OSCILLATION-CANNOT-SCORE
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS

## Related Docs
- docs/simulation_quality/quality_scoring_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE/

## Related Code Areas
- src/simulation_quality/scorers/faction.py
- src/observability/event_shapers.py (FactionShaper)

## Assumptions / Open Questions
- Decided by rpg-planner 2026-12-14: the threshold is DEFEND_BORDER's ambient tension level, computed by the emitters.
- T lives in code (`src/core/faction_thresholds.py`; observability may not import from `src.engine`), not in a data file; moving it is not in this fix's scope.
- Also seen, not in scope unless rpg-planner adds it: `diplomacy_dormant` fires on a late first `diplomatic_transition`, so a run with no transition at all never gets it, unlike the table's "zero diplomatic transitions" row.

## Durable state, lifecycle and clocks
N/A expected: scoring and event payload only.

## Problem
Two FACTION rules can never score.

## Approach
Reproducing test on the shaper's real payload, then the smallest scorer or shaper change.

## Revert Path
Revert the fix commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
