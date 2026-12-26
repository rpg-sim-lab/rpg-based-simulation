---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS
phase: done
date: 2026-12-23
tags: []
---

# TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS

## Title
A decided flight from a hostile holds while the same hostile holds

## Status
DONE

## Disposition
SUPERSEDED

## Disposition Rationale
The hold module this ticket would have extended was removed by PR #1394. The chosen action is held with a head start for every body and every threat, so there is no predator-only hold left to widen, and no diet, faction or kind is read there.

Shown by the brave-body scenario: no change between fight and flight while nothing changed. Not shown: a guard's approach to an attacker before and after; that is measured with town defence step B. The predator rows still marked as known failures stay with TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS.

Owner approval to close with the scored brain: #1093 8067514804 (2026-12-25). Checked by rpg-planner against main 19770e06f by reading source and tests; nothing was run for this check.

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src 1-150; layers 2

## Request Summary
Split from TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS (rpg-planner, 2026-12-23). The owner's "flight holds once decided" covers every flight and is kind-neutral. That ticket holds the predator flight only. Not dispatched.

## Scope
1. `PANIC_RETREAT`, `SAFETY_PRESSURE_RETREAT` and `AVOID_HOSTILE` flights write `fled_from` and keep fleeing while `held_threats` returns one of those bodies.
2. Reproduce a flight from a hostile that stops and restarts before changing code; none has been measured.

## Out of Scope
The predator hold and the flight-leg wake (the parent ticket). `LEASH_RETURN`. Fighting back.

## Acceptance Criteria
1. A scenario shows the gap on the control and none with the hold.
2. No diet, faction or kind logic in `flight_hold.py`.
3. A guard's approach to an attacker is measured before and after.

## Related Tickets
TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/world_rules/knowledge-agency/agency-decision.md (AGENCY-07)

## Related Stored Artifacts
agent-working/staging_artifacts/TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS/plan.md

## Related Code Areas
src/engine/tactical.py, src/engine/tactical_hold.py, src/engine/flight_hold.py

## Assumptions / Open Questions
- A longer hostile flight would also keep guards away from an attacker, so this waits for the fight-back work.

## Durable state, lifecycle and clocks
None beyond the parent's `fled_from`, which lives and ends with the flight task.

## Problem
A flight from a faction hostile can stop and restart while the hostile keeps coming: its threat terms stop at range 4.

## Approach
Reuse `held_threats` at the hostile flight emissions.

## Revert Path
Revert the PR; no stored field changes.

## Implementation Notes

## Test Summary

## Files Changed
none of its own (built by PR #1394).

## Completion Summary
Closed as superseded by TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (PR #1394), 2026-12-26; see Disposition Rationale.

## Closes With
Closes with TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, with scored brain PR 2, approved #1093 8067514804.
