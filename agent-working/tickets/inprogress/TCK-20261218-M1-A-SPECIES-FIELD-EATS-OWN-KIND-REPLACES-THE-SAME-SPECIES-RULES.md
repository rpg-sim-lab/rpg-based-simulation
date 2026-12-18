---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES
phase: open
date: 2026-12-18
tags: []
---

# TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES

## Title
A species field eats_own_kind is the one own-kind rule, and the same-faction predation block holds only between people-kinds

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Request Summary
Item 6 stage R2 of TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (rpg-designer rulings 12-17 and ruling A 12-18, recorded verbatim in the parent ticket). Plan v3 (sha 13680e72236d9cc8) approved by the plan-stage review.

## Scope
Field eats_own_kind; one predicate (can_eat_kind, refuses_own_kind) read by relation(), _usable_carcass, eat_at_corpse_in_place_update; people-only same-faction block; is_wild_creature agreement check; docs, divergence 2.277, parity COMB-372.

## Out of Scope
U-14 and U-15 (allowlisted with a disclosure line); any species set true; unknown-body unification (follow-up todo).

## Acceptance Criteria
See staging plan.md (agent-working/staging_artifacts/TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES/plan.md).

## Related Tickets
TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES

## Related Docs
docs/world_rules/capability-progression/conflict-combat.md, docs/mechanics/03_economic_laws.md, divergence 2.107 and 2.277

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/appraisal.py, hostility.py, known_places.py, tactical_rest.py, src/content/schema.py

## Assumptions / Open Questions
Bars: troll to wolf and any new pair go to rpg-designer before merge; extinction is a STOP. Host slot needed for the kit and the gate-world run.

## Durable state, lifecycle and clocks
None: a static species content field.

## Implementation Notes
Code and tests written, not yet run (host slot pending).

## Test Summary
Not run yet.

## Files Changed
See git diff.

## Completion Summary
Open.
