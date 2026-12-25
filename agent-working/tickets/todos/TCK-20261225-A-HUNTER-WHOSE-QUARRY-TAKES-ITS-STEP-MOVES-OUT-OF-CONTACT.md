---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-HUNTER-WHOSE-QUARRY-TAKES-ITS-STEP-MOVES-OUT-OF-CONTACT
phase: open
date: 2026-12-25
tags: [combat, cognition]
---

# TCK-20261225-A-HUNTER-WHOSE-QUARRY-TAKES-ITS-STEP-MOVES-OUT-OF-CONTACT

## Title
A hunter whose quarry takes its step moves out of contact before it can decide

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
files 3; src 5-20; layers 1

## Request Summary
Found while tracing the CI reds of PR 1363 (executed trace on d136bcc42, hunting scene `test_hunting_kill_to_meat`). At t5 the wolf stands at (87,36) and the goblin moves from (88,37) to (87,37), one tile from it. The wolf's step to (87,37) is refused as claimed. The sidestep moves the wolf to (86,36) with main's count, diagonal to the goblin (with the quarry left out it went to (88,36)). Contact is lost, and no strike follows at that point.

## Scope
1. A hunter beside its quarry does not step out of contact while it waits for its brain.

## Out of Scope
- Waking an idle body beside a hunter (the linked ticket).

## Acceptance Criteria
- A real-kernel scenario with two kinds of hunter: a quarry takes the tile the hunter steps to, and the hunter is still orthogonally beside it at its next decision.
- `test_a_quarry_that_is_not_coming_to_meet_is_stepped_after_as_without_the_rules` is either kept or changed by an explicit ruling.

## Related Tickets
- TCK-20261224-A-HUNTER-BESIDE-ITS-PREY-DOES-NOT-WAKE-IT-SO-IT-IS-BITTEN-BEFORE-IT-DECIDES (the prey's side of a late decision)
- TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY (found under it)

## Related Docs
- docs/engine/known_limitations.md, section 4
- docs/mechanics/02_combat_laws.md, "Two Closing Bodies Meet"

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/movement.py
- src/engine/closing_step.py

## Assumptions / Open Questions
- Waiting on the refused step alone was tried and withdrawn (61aab08bf, reverted): by reading it contradicts the passing-quarry test above.
- The held move ends the tick after contact and the brain decides the tick after that (seen at t49 to t51 of the same trace).

## Durable state, lifecycle and clocks
None expected.

## Problem
The sidestep runs before the brain can answer contact, and can end it.

## Approach
To be planned.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
