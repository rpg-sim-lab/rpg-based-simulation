---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN
phase: open
date: 2026-12-23
tags: []
---

# TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN

## Title
A healthy body that chose a fight makes a safety retreat from the body it attacks; measure how often, then decide

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src 1-150; layers 1

## Request Summary
Finding 2 of rpg-designer's town defence step B note (2026-12-23), from the rows of queue job q348 (`out_region_v1`). The orc judges it can overcome the shopkeeper, is healthy, and still makes a `SAFETY_PRESSURE_RETREAT` at tick 2 in every run, away from the shopkeeper next to it. rpg-designer ruled it is neither fight-back nor step B, so it gets its own ticket and is measured first.

## Scope
1. Measure first, with no `src/` change: how often a body that is not wounded and chose a fight makes a safety retreat from a hostile it judges it can overcome. Split by kind, by the threat term that held (`ADJACENT`, `TARGETED`, `CLOSING`, `OUTMATCHED`) and by who struck first. Report the count beside all safety retreats.
2. Report what followed: the fight resumed, the victim got away, or the attacker was hit while leaving.
3. rpg-designer rules on the fix from those counts. Only then a plan, with a design-fit review.

## Out of Scope
- A defender's choice to stand (town defence step B, #1093 7990181556).
- An attacked body's choice to fight back (TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN).
- Changing a safety pressure value for one kind.

## Acceptance Criteria
1. The counts of scope 1 and 2 on the three corpus worlds, two seeds each, at a named main sha that holds flight step A.
2. A control: the counter reads at least one such retreat in the q348 scene.
3. rpg-designer's ruling is recorded here before any `src/` change.

## Related Tickets
- TCK-20261007-SAFETY-DISPOSITION-TRIGGERS-RETREAT-ON-SIGHT-AGENCY-07 (built the branch)
- TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS (filed on rpg-implementer's flight branch, not on main yet; a hold would make such a retreat longer; read the counts before it lands)

## Related Docs
docs/world_rules/knowledge-agency/agency-decision.md (AGENCY-07); docs/mechanics/04_strategic_cognition.md; docs/engine/contracts/tactical_contract.md section 4

## Related Stored Artifacts
None. Rows on u24desktop: /mnt/data2/rpg-measure/town-defence/out_region_v1.

## Related Code Areas
src/engine/tactical_threat.py (`safety_retreat_warranted`, `present_threat_terms`); src/engine/tactical.py; src/engine/power_judgement.py

## Assumptions / Open Questions
- Starts after flight step A and fight-back land: both change which body retreats.
- Safety pressure is the higher of the need's and the drive's value, so every body with the `humanoid_survival` need gets 0.9. Whether the drive should be able to lower it is part of the ruling.

## Durable state, lifecycle and clocks
None expected.

## Problem
`safety_retreat_warranted` asks only for a cautious body and any present threat term. A victim standing next to its attacker is `ADJACENT`, so the attacker runs from a body it can beat.

## Approach
Count it, then let the designer rule. AGENCY-07 weighs the threat to the subject; it does not name a body that chose this fight.

## Revert Path
The measurement changes nothing. A later fix reverts with its PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
