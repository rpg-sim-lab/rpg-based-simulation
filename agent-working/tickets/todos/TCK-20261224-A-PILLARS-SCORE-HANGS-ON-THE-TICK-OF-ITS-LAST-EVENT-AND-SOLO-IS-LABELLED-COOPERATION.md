---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261224-A-PILLARS-SCORE-HANGS-ON-THE-TICK-OF-ITS-LAST-EVENT-AND-SOLO-IS-LABELLED-COOPERATION
phase: open
date: 2026-12-24
tags: [calibration]
---

# TCK-20261224-A-PILLARS-SCORE-HANGS-ON-THE-TICK-OF-ITS-LAST-EVENT-AND-SOLO-IS-LABELLED-COOPERATION

## Title
A pillar's score hangs on the tick of its last event, and SOLO is labelled as cooperation

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 5; src <50; layers 1

## Request Summary
Two notes from reading the guild join traces (TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES), filed on rpg-planner-ubuntu's word. Not dispatched.

1. RULING ASKED. `normalized_score` divides by `max(current_tick // 4, last_event_tick)`. The contract states this on purpose (`docs/simulation_quality/quality_scoring_contract.md` 4.4, TCK-20260702-SIMQ-UPLIFT-GRADE-DECAY), and it applies to every pillar with a scored event (`quality_report.py`, one loop over all pillars). For a pillar with few late events, one more event can move the score by a factor of two or more.
   Seen on urban_political seed 126, 1000 ticks, NARRATIVE (base c25326c88, head b1750f2ce): 0.983 -> 2.293. The summed deltas rise only 11% (859 -> 956). On base one `quest_started` at tick 874 sets the divisor to 874; on head the last event is at tick 417. Head's deltas over base's divisor give 1.09, so about 1.20 of the 1.31 move is the divisor.
2. LABEL. `scorers/social.py` gives every `cooperation_event` the reason "cooperation event (joint task or help accepted)" and the same positive delta, also when the decision is SOLO or DEFER_NO_PARTNER. On hero_guild_routing seed 43, 1000 ticks, head: 4713 of 7217 events are SOLO, 1385 DEFER_NO_PARTNER, 479 JOIN_PARTY.

## Scope
1. A ruling by the rule owner: does the divisor stay, or does it stop depending on one event? No code before the ruling.
2. The reason text says what the event is: a decision, with its kind. Whether SOLO and DEFER_NO_PARTNER should earn a positive delta is part of the same ruling.
3. If a score changes: the contract text, the pins and the calibration in the same change.

## Out of Scope
Why a body re-decides every tick: TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK.

## Acceptance Criteria
- The ruling on the divisor is recorded in the contract, with its reason.
- No reason text calls a SOLO or DEFER_NO_PARTNER decision a joint task or accepted help.
- A changed score is shown on the standard cells before and after.

## Related Tickets
TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK, TCK-20260702-SIMQ-UPLIFT-GRADE-DECAY

## Related Docs
docs/simulation_quality/quality_scoring_contract.md

## Related Stored Artifacts
None.

## Related Code Areas
src/simulation_quality/quality_report.py, src/simulation_quality/scorers/social.py, config/simulation_quality/scoring_weights.yaml

## Assumptions / Open Questions
Whether the divisor needs a change at all: it cures the grade decay it was made for.

## Durable state, lifecycle and clocks
None.

## Problem
A reader of a score move cannot tell more events from a shorter divisor, and "cooperation" counts mostly bodies that chose to act alone.

## Approach
Ruling first; then the text, and the score only if the ruling asks for it.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
