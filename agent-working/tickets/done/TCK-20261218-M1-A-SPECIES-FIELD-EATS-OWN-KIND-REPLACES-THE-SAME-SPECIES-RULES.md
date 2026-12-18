---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES
phase: done
date: 2026-12-18
tags: []
---

# TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES

## Title
One declared food-taboo list, read by the diet check, replaces the same-species and same-faction eating rules

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Request Summary
Item 6 stage R2 of TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (rpg-designer rulings 12-17 and ruling A 12-18, recorded verbatim in the parent ticket). Approved plan v6 (sha 01d865d9, plan-stage design review APPROVED_WITH_NOTES, notes folded). Owner decisions: #1093 7835337051 (one food-taboo list, no people branch) and #1093 7835620934 (the faction record stands in for a culture list behind culture_taboos_of(body)).

## Scope
Species and faction food_taboos (closed vocabulary = the matcher table in src/core/food_taboos.py); engine reader in appraisal.py (culture_taboos_of is the stand-in seam); relation(), _usable_carcass, eat_at_corpse_in_place_update read it; people factions declare own_faction; docs, divergence 2.277, parity COMB-372; gate-world predation-by-pair report.

## Out of Scope
U-14 and U-15 (allowlisted with a disclosure line); any species set true; unknown-body unification (follow-up todo).

## Acceptance Criteria
See staging plan.md (agent-working/staging_artifacts/TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES/plan.md).

## Related Tickets
TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES

## Related Docs
docs/world_rules/capability-progression/conflict-combat.md, docs/mechanics/03_economic_laws.md, divergence 2.107 and 2.277

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES/ (plan.md v6, investigation.md, test_plan.md, design_note_relation_memo.md (withdrawn)).

## Related Code Areas
src/engine/appraisal.py, hostility.py, known_places.py, tactical_rest.py, src/content/schema.py

## Assumptions / Open Questions
Bars: troll to wolf and any new pair go to rpg-designer before merge; extinction is a STOP. Host slot needed for the kit and the gate-world run.

## Durable state, lifecycle and clocks
None: a static species content field.

## Implementation Notes
v6 code and tests written, NOT yet run (kit pending a host slot).

## Test Summary
Kit v5 (q100, head f6e34db10, base d7d6e8243), exit 0, failed steps none; evidence label: executed. 24 new tests passed (including the three species-pair tests); unit/engine, content, content_semantics, core, combat, observability, mechanic_scenarios, integration, tools and 100 @slow tests run. 5 reds, none R2's: see test_plan.md (reds mapped by test id). Tick median head/base 1.012 / 1.024 / 0.968 (bar 1.03); trajectory and t0 hashes equal in all worlds; mypy 0 new; import_contracts 17 kept 0 broken; code health OK. Repo-config ruff I001/F on every touched file: clean except two pre-existing findings (src/content/schema.py, tests/unit/engine/test_appraisal.py), fixed in the two new test files at 107745cdf.

## Files Changed
src/core/food_taboos.py (new), src/content/schema.py, src/engine/appraisal.py, src/engine/hostility.py, src/engine/known_places.py, src/engine/tactical_rest.py, data/content/social/factions.yaml, registries/mechanisms.yaml, tests/architecture/name_switch_allowlist.yaml, tests and docs listed in plan.md. See git diff d7d6e8243..HEAD.

## Completion Summary
One declared food-taboo list (species default own_species, culture list stand-in on the faction record behind culture_taboos_of) replaces the hard-coded same-species and same-faction eating rules and the eats_own_kind bool. Behaviour: trajectory unchanged in the three gate worlds; spider and wolf may now eat each other (no shared culture between wild kinds; 0 occurrences in q94 and q100). Pair-facts holder tried and withdrawn; species-pair memo brought the tick cost under the bar. Known limits are in divergence 2.277 and the follow-up todo.

## Problem
Two hard-coded rules (same species, same faction) decided what a body would not eat, so a new kind or culture needed a code branch.

## Approach
One declared food_taboos list per species (default own_species) plus a culture list (stand-in on the faction record, behind culture_taboos_of), read by one generic check in the diet gate; a catalogue-pure species-pair memo keeps the tick cost under the bar.

## Revert Path
Revert the PR: restores the eats_own_kind bool and the two hard-coded rules; data/content/social/factions.yaml food_taboos keys revert with it.
