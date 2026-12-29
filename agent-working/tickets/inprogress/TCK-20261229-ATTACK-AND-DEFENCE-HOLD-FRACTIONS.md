---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS

## Title
Attack and defence may hold fractions

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 40; src 100-250; layers 3

## Request Summary
Approved by the owner on 2026-12-29 (#1093 8171585807): attack and defence may hold fractions; the final damage is still cut down to a whole number. First of the changes that must land before the level-up points (#1093 8170315719).

## Scope
1. The attack, the defence and their two base terms hold fractions. A point of strength gives half a point of attack, a point of vitality 0.3 of defence, each time.
2. Nothing on the way cuts them: attribute terms, spawn, class growth, gear, traits, wounds.
3. The damage is cut down to a whole number at the end, at least 1, as today (3.9 becomes 3).
4. Pages and exports show one decimal at most.

## Out of Scope
New attribute uses, health in fractions (health stays whole), any change of a formula or a number in data.

## Acceptance Criteria
- One point of strength more gives exactly 0.5 more attack, one of vitality 0.3 more defence, at every height.
- A body spawned from a profile has exactly the profile's attack and defence, also after its stats are derived again.
- Ten times the same derivation gives the same number, bit for bit; the sum in another order of bodies too.
- Damage is a whole number, at least 1.
- An old save loads.
- Real kernel, default flags, two kinds or more, a final result and a control.
- The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- Builds on TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST.
- TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE builds on this.
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
Mechanics Bible 01 (derived combat stats) and 02 (damage formula), the damage formula contract, the attribute progression contract.

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS/`

## Related Code Areas
The derivation of combat stats, the blow choice, the damage sum, the builder.

## Assumptions / Open Questions
No new version of the state hash: no field is added or removed. The hashes of worlds move because the numbers do.

## Durable state, lifecycle and clocks
The four numbers exist already and are saved; only their kind of number changes. No new state, no clock.

## Problem
Half a point of attack from strength and 0.3 of defence from vitality are cut away, so four of ten points of strength and two of three of vitality show nothing.

## Approach
Let the four numbers hold fractions from the derivation to the damage sum and cut only the damage.

## Revert Path
Revert the PR. A save made with it holds fractions, which the older code reads too.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
