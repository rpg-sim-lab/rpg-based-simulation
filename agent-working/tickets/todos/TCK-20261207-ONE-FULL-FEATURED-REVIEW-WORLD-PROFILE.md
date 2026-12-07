---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261207-ONE-FULL-FEATURED-REVIEW-WORLD-PROFILE
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-ONE-FULL-FEATURED-REVIEW-WORLD-PROFILE

## Title
One full-featured review world profile, with everything that works switched on, for three-view reviews and baselines

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
W3 of TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1, after W1. One world profile with every flag W1 marks as working switched on, and W2's content. Used for the three-view reviews and baselines.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
1. A world profile in data/, using the W1 verdicts.
2. A baseline on it with A1 and A2, under an S9.
3. testing-planner gets an fyi. Adding it to the gate world set is the owner's call.

## Out of Scope
- Changing the 3 gate worlds.
- Switching flags on in other profiles.

## Acceptance Criteria
- The profile compiles and runs 5000 t with no crash.
- The baseline is recorded.
- Docs name it as the review world.

## Related Tickets
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1
- TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON
- TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES

## Related Docs
- docs/guides/feature_flags.md

## Related Stored Artifacts
- none

## Related Code Areas
- data/content/ (world profiles)

## Assumptions / Open Questions
- Waits for TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON.

## Durable state, lifecycle and clocks
A new data profile.

## Problem
Reviews see a trimmed world.

## Approach
Build the profile after W1, then baseline it.

## Revert Path
Revert the data commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
