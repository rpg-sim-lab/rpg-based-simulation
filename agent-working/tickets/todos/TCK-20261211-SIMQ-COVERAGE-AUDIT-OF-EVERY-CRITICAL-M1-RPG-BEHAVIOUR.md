---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR
phase: open
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR

## Title
SimQ coverage audit: for every critical M1 RPG behaviour, name the SimQ events and pillar that see it, or mark it as a gap

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P1

## Request Summary
Owner decision 2026-12-11 (#1093 7608097334): SimQ is maintained as the integration and end-to-end test source for ALL critical M1 RPG logic. Events may be added or adjusted, and new pillars added. Balance tuning stays later. This audit comes first; the gap-closing tickets are filed from its matrix. Owner: rpg-planner (SimQ paths are the rpg domain). Read-only and cheap.

## Scope
1. A coverage matrix, one row per behaviour:
   - birth;
   - death and starvation (including why max hunger never kills: cite TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT item 3);
   - hunger and eating;
   - combat motives;
   - known places and search;
   - work, shops and door refusals;
   - inns and lodging;
   - reflexes (the reflex trace from #1096);
   - levelling and progression;
   - strategy and goals.
   Columns:
   - the src producer (file:function);
   - the event type(s) the extractor emits for it (src/observability/extraction/, event shapers);
   - the SimQ pillar and scorer rule that read it (src/simulation_quality/, config/simulation_quality/);
   - the corpus test or anchor that pins it (tests/unit/worldassembly/test_corpus_diversity.py and others);
   - **event-data check** (owner addendum, #1093 latest 2026-12-11): which event-data evidence covers it beyond the grade. Per-behaviour counts and rates; per-entity timelines (knew, sought, did, why); distributions by kind and world; invariant and anomaly checks over events. Name an existing check, or propose one. The test case is a body at max hunger for thousands of ticks without eating or dying (the S2b-i crowded_frontier orcs 34/37/38), which must be flagged even with every grade green.
   - the verdict: COVERED / PARTIAL (the event exists but no pillar reads it, or no anchor) / GAP;
   - the proposed fix (new event, adjusted event, pillar wiring, new pillar).
2. Every row gives file:line, labelled inspected or executed. Static search first (search_docs, graphify, grep). Run nothing unless a row cannot be settled by reading; then ask for a host slot.
3. The matrix goes in this ticket's stored artifacts. rpg-planner files the gap tickets from it.

## Out of Scope
Fixing any gap (separate tickets), balance tuning, and re-anchoring (done in the gap tickets with the 8-seed method).

## Acceptance Criteria
- All 10 behaviours have a row with a verdict and evidence.
- Every row's event-data column names an existing check or a proposed one, and E2E and gate reads assert on event data, not only grade bands.
- Every PARTIAL or GAP row has a proposed fix, and names where a new pillar's definition is a design question for the owner.

## Related Tickets
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT
- TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES (PR #1098)
- TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED (#1096)
- TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES (the 8-seed method)

## Related Docs
- docs/simulation_quality/, docs/event_ledger/, docs/mechanics/01-07

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/simulation_quality/, src/observability/extraction/, src/observability/event_shapers.py, config/simulation_quality/, tests/unit/worldassembly/test_corpus_diversity.py

## Assumptions / Open Questions
- Standing rule from the same decision: every PR that adds or changes RPG behaviour names its SimQ coverage, or "none, on purpose, because ...", and the fresh-eyes reviewer checks it. rpg-planner applies it now. The PR template text is agent-working's (fyi sent).

- Owner decision #1093 7608142489 (SimQ multipliers): light re-balancing is allowed, aiming for a simple structure, not balanced grades. After this matrix, rpg-planner files ONE small structure ticket ahead of the gap tickets:
  - one data row per event (pillar, category, weight), with category defaults so most events carry no number;
  - per-pillar rate normalisation;
  - a per-event contribution cap;
  - a check that fails on an event with no row.
  No per-weight fine-tuning. The audit should note, per pillar, how its events are weighted today (inspected) so that ticket has its starting point.

## Durable state, lifecycle and clocks
None (read-only).

## Problem
SimQ does not demonstrably cover all critical M1 RPG logic.

## Approach
A static coverage matrix, then gap tickets.

## Revert Path
None needed (read-only).

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
