---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS

## Title
FACTION's tension_active and all_factions_neutral rules read payload fields no emitter sets

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
`FactionScorer` scores `faction_tension_delta` only when the payload has `threshold_crossed` (rule `tension_active`, +2) or `all_neutral` (rule `all_factions_neutral`, -25). `FactionShaper` sends only `faction_id` and `delta`, and nothing else in `src/` sets either field, so both rules can never score. `tension_oscillation` counts its own tag, so it can never start either. Found while tracing TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE.

## Scope
- Make `tension_active` and `all_factions_neutral` score as the FACTION table in docs/simulation_quality/quality_scoring_contract.md describes them; say what `tension_oscillation` then needs.
- A test that reproduces each dead rule first, using the payload the shaper really emits.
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
- What "threshold" `tension_active` means (the diplomatic state thresholds, or another) and who computes it: decide with rpg-planner before the fix.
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
