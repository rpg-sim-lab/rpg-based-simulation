---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES
phase: open
date: 2026-12-25
tags: [lifecycle]
---

# TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES

## Title
Life stages are declared per species in data, founders start at spread ages, and young has one definition

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 12; src medium; layers 2

## Request Summary
Follow-up of the calendar study (TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS). WAITS for the owner's choice of direction; do not start before it.

## Scope
1. Maturity, elder and death ages per species, in data.
2. Founders, generated monsters and risen bodies start at spread ages with the matching stage.
3. One definition of young, used by the routine boost and the life stage.
4. The world-evolution and entity chapters of the Mechanics Bible state the values from data.
5. The age of death varies per body (seeded, about 10 to 15% either side, the range in data).
6. Birth spacing per species is set together with the death rate.

## Out of Scope
The calendar itself (TCK-20261119-THE-CALENDAR-IS-DECLARED-IN-CONFIGURATION-NOT-IN-CODE). Death rates.

## Acceptance Criteria
1. No life-stage boundary or lifespan literal in src.
2. Two species with different values grow up at different ages in one real-kernel run, with a control.
3. Founders of one world do not all reach a stage on the same tick.
4. Litter mates do not die of age on one tick, and the same seed gives the same ages.

## Related Tickets
- TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS
- TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA (same values, one set; the first step of item 1)
- TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG
- TCK-20260904-TEMPORAL-FANTASY-YEAR-AGING-MIGRATION (the confirmed ages the chosen direction would replace)
- TCK-20261119-THE-CALENDAR-IS-DECLARED-IN-CONFIGURATION-NOT-IN-CODE (holds the calendar and tick tuning constants, not per-species ages)

## Related Docs
docs/brainstorm/2026-12-25-calendar-and-generations.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS/investigation.md

## Related Code Areas
src/ai/life_stage.py; src/domains/demographics/cohort.py; src/core/state.py (LifecycleComponent); src/systems/world_systems/routine.py

## Assumptions / Open Questions
The numbers per species are a design step with rpg-designer.

## Durable state, lifecycle and clocks
age_ticks and life_stage exist; per-species values are content, loaded once.

## Problem
One lifespan serves every species, boundaries are copied by hand, and all founders are adults of age zero.

## Approach
Data first at today's values, then the chosen values.

## Revert Path
Revert the PR.

## Implementation Notes


## Test Summary


## Files Changed


## Completion Summary

