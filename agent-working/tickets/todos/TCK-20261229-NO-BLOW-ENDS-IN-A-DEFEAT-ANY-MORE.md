---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-NO-BLOW-ENDS-IN-A-DEFEAT-ANY-MORE
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-NO-BLOW-ENDS-IN-A-DEFEAT-ANY-MORE

## Title
No blow ends in a "defeat" any more: remove the outcome and its slow test

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 8; src 0-60; layers 3

## Request Summary
A blow could end as KILL or, for a caller that asked for a blow that does not kill, as DEFEAT. The last such caller was the free blow, removed on 2026-12-29 (#1494). The slow test `test_defeat_deaths_are_recorded_in_unscripted_corpus_play` plays a world until the first DEFEAT, finds none, and runs out of time on main. Found by the host check of #1498; measured with the test's own kernel over 800 ticks a seed (readings in the Problem section).

## Scope
1. Confirm by a search that nothing passes a non-lethal blow (code, data, scenarios, saved states).
2. Remove the `is_lethal` choice of a blow and the DEFEAT outcome, or say in the ticket which planned rule needs it (surrender, a duel, capture) and keep it for that.
3. (Moved out 2027-01-01: testing-planner restates the slow test under a ticket of its own; not done here.) The slow test asks the same of what is left: every death by a blow in a played world is a recorded death with its reason, killer and tick, and the body is no longer active. It must meet at least one such death inside its limit.
4. Readers of the reason DEFEAT (tick facts, daily report): old run data must still load.

## Out of Scope
What a blow does. Deaths by hazard, hunger and age.

## Acceptance Criteria
- No code path yields DEFEAT, or the ticket names the rule that keeps it.
- A small equality run: same final states before and after.

## Related Tickets
- TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC (goes first: it edits the same lines)
- TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP
- TCK-20261001-DEFEAT-REBIRTH-CONVERTED-TO-DEATH-BY-PASSIVE-HP-GATE

## Related Docs
docs/mechanics/02 (combat outcome)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
The combat resolution, the lifecycle's death by a blow, the tick facts

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
The death reason on the lifecycle record loses one possible value.

## Problem
The test's own world and kernel, up to 800 ticks a seed, on the walking-clock branch (2026-12-29): seeds 44, 42, 43, 45, 46 give no DEFEAT and 16, 14, 11, 12, 10 deaths by a blow. On main (e5e814bcb) the same five seeds give none either, with 17, 15, 11, 15, 14 deaths by a blow.

## Approach
Remove what nothing reaches; ask the test's question of real deaths.

## Revert Path
Revert the pull request.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
