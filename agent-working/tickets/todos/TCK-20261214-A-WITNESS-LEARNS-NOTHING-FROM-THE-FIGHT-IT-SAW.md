---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-A-WITNESS-LEARNS-NOTHING-FROM-THE-FIGHT-IT-SAW
phase: open
date: 2026-12-14
tags: [combat]
---

# TCK-20261214-A-WITNESS-LEARNS-NOTHING-FROM-THE-FIGHT-IT-SAW

## Title
A witness to a fight gets only a passive estimate of both fighters, so seeing a wolf kill a guard teaches no more than seeing the wolf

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
files 4; src 30-120; layers 1

## Request Summary
Found by TCK-20261214-STRAT-273-SECTION-13-BUILT-BUT-LEDGER-STILL-MISSING (STRAT-373). Bible ch04 §13.7 says witnessing a real fight is a third information tier, better than passive observation and worse than personal combat. `phase.py::_apply_witnessed_combat` finds witnesses correctly but writes `OpponentPerceptionService.estimate()`, a plain passive estimate with STRAT-372's noise, and only raises salience (outcome_severity=0.3). **HELD until after M1** (owner #1093 7609112756), for the cognition milestone. It belongs with rpg-designer's wolf-appraisal fyi and the hunt-search ticket.

## Scope
Design (with rpg-designer) how the fight's outcome (who won, damage dealt, kill) moves the witness's estimate, between the passive estimate and CombatLearning's personal update. Then implement it, test it, set STRAT-373 to verified, and remove the §13.7 limit line.

## Out of Scope
Hearsay and group power (§13.8).

## Acceptance Criteria
1. After seeing A beat B, a witness's estimate of A is nearer A's true power than a passive look gives, and less near than A's opponent's own learning gives (unit test).
2. Deterministic (§13.9).
3. SimQ anchor sample re-measured before readiness (a behaviour PR).

## Related Tickets
TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER; TCK-20261214-STRAT-273-SECTION-13-BUILT-BUT-LEDGER-STILL-MISSING.

## Related Docs
docs/mechanics/04_strategic_cognition.md §13.5, §13.7; parity STRAT-373, STRAT-372.

## Related Stored Artifacts
None.

## Related Code Areas
src/domains/combat_engagement/{phase,perception,learning}.py.

## Assumptions / Open Questions
How strong witness learning should be is a design question (fun, not realism; owner #1045 7572551320).

## Durable state, lifecycle and clocks
Uses the existing OpponentModel store (cognition.memory.combat.opponent_stats); no new state expected.

## Problem
The third tier exists in name only.

## Approach
To be designed after M1.

## Revert Path
Revert the PR; the witness falls back to the passive estimate.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
