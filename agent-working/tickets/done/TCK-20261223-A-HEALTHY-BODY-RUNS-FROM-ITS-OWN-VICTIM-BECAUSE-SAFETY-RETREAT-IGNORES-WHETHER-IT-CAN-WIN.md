---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN
phase: done
date: 2026-12-23
tags: []
---

# TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN

## Title
A healthy body that chose a fight makes a safety retreat from the body it attacks; measure how often, then decide

## Status
DONE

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
Amended by rpg-planner, 2026-12-24. The three-world counts and the separate ruling are dropped: the owner replaced such runs (#1093 8024911069), and the approved scored brain (8026826158) replaces the safety retreat itself.
1. The scored brain's first slice (PR 2 of TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA) decides this case by comparing striking with fleeing.
2. This ticket closes with that PR. No code of its own.

## Out of Scope
- A defender's choice to stand (town defence step B, #1093 7990181556).
- An attacked body's choice to fight back (TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN).
- Changing a safety pressure value for one kind.

## Acceptance Criteria
- [x] 1. `test_a_healthy_orc_beside_the_shopkeeper_it_attacked_goes_on_striking_and_does_not_retreat` (the q348 pair with its catalog numbers, a way out staged), in `tests/unit/tactical/test_no_strike_on_sight_and_the_lethal_blow.py`. Criterion: the orc beside the shopkeeper it attacked (the q348 scene), healthy and able to win, goes on striking and does not retreat.

## Related Tickets
- TCK-20261007-SAFETY-DISPOSITION-TRIGGERS-RETREAT-ON-SIGHT-AGENCY-07 (built the branch)
- TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS (filed on rpg-implementer's flight branch, not on main yet; a hold would make such a retreat longer; read the counts before it lands)

## Related Docs
docs/world_rules/knowledge-agency/agency-decision.md (AGENCY-07); docs/mechanics/04_strategic_cognition.md; docs/engine/contracts/tactical_contract.md section 4

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN/ (written at close). Rows on u24desktop: /mnt/data2/rpg-measure/town-defence/out_region_v1.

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
No code of its own: the scored comparison of TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA replaces the safety retreat, and whether the body can win is part of the bids.

## Revert Path
Revert the PR that carries the scored comparison.

## Implementation Notes
The `SAFETY_PRESSURE_RETREAT` branch is deleted with the other reflex retreats (divergence 2.295). The separate count of how often it fired was not made as part of this closure. The stored artifacts were written at close: this ticket has no code of its own.

## Test Summary
Result: the criterion row passed in the queued runs out_run10 and out_run11 (both runs had other failing rows: 28 and 14); it was not run again at the final head.

## Files Changed
- agent-working/tickets/done/TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN.md (the criterion row is committed under TCK-20261209)

## Completion Summary
Closed by the scored comparison, no code of its own: the healthy orc beside the shopkeeper it attacked goes on striking and does not retreat.

## Closes With
Closes with TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, with scored brain PR 2, approved #1093 8067514804.
