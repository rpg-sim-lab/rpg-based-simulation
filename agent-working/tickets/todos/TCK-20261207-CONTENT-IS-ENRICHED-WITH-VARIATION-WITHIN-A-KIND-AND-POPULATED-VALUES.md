---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES

## Title
Content is enriched: variation within a kind, populated values and preferences, richer archetypes and wealth sources

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
W2 of TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1, after M1. The brief §2 found:
- 25 humans share 2 attribute sets and 1 aptitude set;
- ValuePreferenceProfile is never populated;
- wealth sits with one or two merchants.
rpg-designer's B5 (individuality) is the design input.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
1. Design (from B5): how much a kind varies, and where values and preferences come from.
2. Data additions in data/content: archetypes, value and preference profiles, wealth sources. Any changed existing value is an owner ask.
3. Measure with A2's within-kind divergence, against the baseline.

## Out of Scope
- Engine changes beyond reading the new data.
- Balance tuning.

## Acceptance Criteria
- Within-kind divergence and value population are measured above the A2 baseline on the gate worlds, under an S9.
- New values are listed as additions.
- Tests and docs.

## Related Tickets
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE

## Related Docs
- docs/mechanics/01_entity_anatomy.md
- brief 7471390157 §4 B5 and §6

## Related Stored Artifacts
- none

## Related Code Areas
- data/content/
- archetype factory
- genetics and aptitude profiles

## Assumptions / Open Questions
- Waits for M1 to end and for the designer's B5 draft.

## Durable state, lifecycle and clocks
Content only; values live in data/.

## Problem
Bodies of a kind are near-clones and values are empty.

## Approach
Design from B5, add data, then measure.

## Revert Path
Revert the data commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
