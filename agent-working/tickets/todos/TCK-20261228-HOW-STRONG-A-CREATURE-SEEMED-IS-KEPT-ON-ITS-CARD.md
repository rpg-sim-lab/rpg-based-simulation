---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-HOW-STRONG-A-CREATURE-SEEMED-IS-KEPT-ON-ITS-CARD
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-HOW-STRONG-A-CREATURE-SEEMED-IS-KEPT-ON-ITS-CARD

## Title
How strong a creature seemed is kept on its card

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 10; src 80-200; layers 2

## Request Summary
Part 3c of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Memory design v2, step 2b.

## Scope
1. The strength estimate moves onto the card, written only on a change.
2. A calm look never makes a frightening memory smaller (law 7).
3. The separate opponent record goes with it.

## Out of Scope
Fading; errors of beginners; judging a kind from its fights.

## Acceptance Criteria
- A dangerous enemy comes back after a quiet week and is still judged dangerous; a control without the first meeting is not.
- Seeing an old enemy again without a fight does not lower how much he matters.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS (goes first)
- TCK-20261201-A-NEWLY-LEARNED-OPPONENT-MODEL-CAN-BE-EVICTED-THE-SAME-TICK-BY-A-LOWER-SALIENCE-OBSERVATION
- TCK-20261214-A-WITNESS-LEARNS-NOTHING-FROM-THE-FIGHT-IT-SAW
- TCK-20261207-COGNITION-C5B-STRENGTH-IS-JUDGED-FROM-PRIORS-VISIBLE-CUES-AND-FIGHT-HISTORY

## Related Docs
docs/plans/systemic_world/memory_foundation_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/core/cognition.py; the power judgement and its readers

## Assumptions / Open Questions
None now.

## Durable state, lifecycle and clocks
The card of 3b gets one fact; the old record is removed, old checkpoints load.

## Problem
Seeing an old enemy in peace resets how much he matters (seen in a run: 0.51 fell to 0.14), so he is forgotten first.

## Approach
Move the estimate, keep the one power judgement as its reader.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
