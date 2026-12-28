---
status: historical
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA
phase: done
date: 2026-11-27
tags: [lifecycle]
---

# TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA

## Title
The life-stage age boundaries move from src/ai/life_stage.py into data/.

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-27, SKIPPABLE per rpg-designer (review c34e8f1b). LifeStageService.get_stage_for_age hard-codes the boundaries (CHILD below 3,456,000 ticks, life_stage.py:53). Sim settings belong in data/.

## Scope
- Move the boundaries to a data file, loaded and validated; same values, so hash-equal.

## Out of Scope
- Changing the values.

## Acceptance Criteria
- No hard-coded boundary left; run hash equal.

## Related Tickets
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
- overlap scan: none known.

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES/ (plan.md, design_fit_review.md)

## Related Code Areas
- src/ai/life_stage.py

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- None new unless stated in Scope.

## Problem
The age boundaries were src constants, one set for every kind.

## Approach
Each species declares its life stages in data, at today's values (grown at 1440 days, old at 7200, dies at 8400). One reader, one place that stamps a new body.

## Revert Path
Revert the PR; no saved state changes shape.

## Implementation Notes
- A living body whose species has no row fails with a typed error at world compile, birth and spawn of the archetype factory. The generator's spawns and `species_builder` do not refuse; `species_builder` warns (TCK-20261220-WORLD-BOSS-AND-MAGICAL-DEMONIC-KINDS-BECOME-SPECIES-IN-CONTENT).
- A compile stamps a start of life only where content declares the population's species; a population the context does not cover keeps a role label as kind.
- `max_age_ticks` is now optional. Legacy worlds compiled without a context, and kinds with no block, carry no maximum age.

## Test Summary
- Equal state hashes, base 19770e06f against f6b6800fd, seed 42, 500 ticks, frontier_living_world and lifecycle_full_coverage_world. Source changed after f6b6800fd (code-health splits and one warning); repeated on frontier_living_world at the new commit: equal (final 2e4076aa4503).
- No birth or rising happened in the 500 ticks, so the hash run does not exercise those two paths; tests do.
- mypy gate and code-health check pass.

## Files Changed
- src/content, src/core, src/entities, src/worldbuilding, src/worldassembly, data/content/living/species.yaml, three docs and tests; see the diff.

## Completion Summary
- Life stages are declared per species; behaviour unchanged on the two worlds run.
