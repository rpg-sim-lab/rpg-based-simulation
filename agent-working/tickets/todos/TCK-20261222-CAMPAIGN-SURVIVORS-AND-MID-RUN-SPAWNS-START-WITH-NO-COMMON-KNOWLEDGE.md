---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-CAMPAIGN-SURVIVORS-AND-MID-RUN-SPAWNS-START-WITH-NO-COMMON-KNOWLEDGE
phase: open
date: 2026-12-22
tags: [cognition, self-model]
---

# TCK-20261222-CAMPAIGN-SURVIVORS-AND-MID-RUN-SPAWNS-START-WITH-NO-COMMON-KNOWLEDGE

## Title
Campaign survivors and mid-run spawns start with no common knowledge

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 5; src 1-150; layers 2

## Request Summary
Found by rpg-implementer-3 on 2026-12-22 while planning KindExperience (TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER); widened and filed by rpg-planner the same day. Evidence is inspection only, nothing was run.

Bodies made at world compile, by the archetype factory (births included) and by the entity spawner get `default_self_model()`, which seeds KNOW-04's common knowledge. Bodies started from `species_builder` (`src/entities/checked_builder.py:11`) keep the empty `SelfModelBundle` of `V2EntityBuilder` (`src/core/builder.py:130`). Its callers:
- campaign survivors: `src/domains/campaigns/survivor_rebuild.py:39`, so a survivor forgets all common knowledge at every new episode;
- the campaign runner's heroes: `src/domains/campaigns/runner.py:52`;
- the four mid-run spawners: `src/systems/world_systems/generator.py:148, :173, :202, :230`.

Such a body believes every kind is `medium` danger, because `believed_danger_rank` falls back to the neutral level.

## Scope
- Seed common knowledge in the one shared start (`species_builder`), or at each caller if a caller must not have it; say why in the plan.
- Check at runtime that a body from each of the six call sites holds the seeded facts.
- Decide what a survivor carries: the common knowledge again, and its own learned ratings if KindExperience has landed by then.

## Out of Scope
- `src/testing`, `src/certification` and `src/perf` scenario bodies built straight from `V2EntityBuilder`.
- Learning from fights (TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER).

## Acceptance Criteria
- [ ] A test per call site shows the new body holds the same common-knowledge facts as a compiled body.
- [ ] A survivor of episode 1 holds them in episode 2.
- [ ] Hash moves are listed by world, with their cause; KNOW-04's limits line and the parity row are updated.

## Related Tickets
- TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER
- TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL

## Related Docs
- docs/world_rules/knowledge-agency/knowledge-information.md (KNOW-04)

## Related Stored Artifacts

## Related Code Areas
- src/entities/checked_builder.py
- src/domains/campaigns/survivor_rebuild.py
- src/domains/campaigns/runner.py
- src/systems/world_systems/generator.py
- src/content/common_knowledge_seed.py

## Assumptions / Open Questions
- P3 because the M1 gate worlds are not campaigns, and the seed 42 killers probe of frontier_living_world logged no mid-run spawn calls. Raise it if a gate world spawns mid-run.

## Durable state, lifecycle and clocks
No new state. `self_model.knowledge` is filled at build on more paths; a survivor gets it at each rebuild.

## Problem
KNOW-04 says a subject may start with declared common knowledge. Two families of build paths skip it silently, so those bodies judge every kind as equally dangerous.

## Approach
Seed in the shared checked start, so a new caller cannot forget it.

## Revert Path
Revert the PR; the bodies start empty again.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
