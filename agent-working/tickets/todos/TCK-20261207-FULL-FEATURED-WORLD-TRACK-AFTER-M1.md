---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1

## Title
Full-featured world track after milestone 1: flag verdicts, richer content and one full-featured review world

## Status
EPIC_SCOPED

## Tier
epic

## Type
feature

## Priority
P2

## Request Summary
Owner direction, verbatim (#1045 7471418804): "also I think enrich the data and world, like previously you said that the world run turn off some feature flags, which not show the full featured simulation, should think after M1 or something". Placed after M1, alongside the cognition milestone (roadmap §12.3). **Not dispatched until M1 ends.**

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
Children, in order:
- TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON
- TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES
- TCK-20261207-ONE-FULL-FEATURED-REVIEW-WORLD-PROFILE, after W1

## Out of Scope
- Part A (A3 trials run during M1 under their own ticket).

## Acceptance Criteria
- Each child closes. W3's world is used for the three-view reviews and the baselines.

## Related Tickets
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME (evidence for W1)
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE

## Related Docs
- docs/plans/systemic_world/roadmap.md §12.3
- brief 7471390157 §6

## Related Stored Artifacts
- none

## Related Code Areas
- data/content/, src/domains/optimization/feature_flags.py

## Assumptions / Open Questions
- Track only.

## Durable state, lifecycle and clocks
Per child.

## Problem
Reviews and baselines see a trimmed world with thin content.

## Approach
Three children after M1.

## Revert Path
Epic; children revert separately.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
