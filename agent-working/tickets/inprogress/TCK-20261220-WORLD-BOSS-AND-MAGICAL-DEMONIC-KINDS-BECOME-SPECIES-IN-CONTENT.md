---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261220-WORLD-BOSS-AND-MAGICAL-DEMONIC-KINDS-BECOME-SPECIES-IN-CONTENT
phase: open
date: 2026-12-20
tags: []
---

# TCK-20261220-WORLD-BOSS-AND-MAGICAL-DEMONIC-KINDS-BECOME-SPECIES-IN-CONTENT

## Title
World-boss and magical-demonic kinds become species in content, so no production body perceives with the unknown-kind baseline

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-150; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-20 from the fresh-eyes review of #1183 (finding F1); status OPEN, held until M1 closes. world_boss (boss.py:169, calamity.py:84) and magical_demonic_entity (calamity.py:64) are production kinds with no species entry, so under ruling B (2.210 item 3) they pass species_builder and perceive with the baseline senses. Both are behind flags that are OFF by default.

## Scope
1. rpg-designer rules what each kind is (a species with its own sense profile, a template over an existing species, or a label like bear/harpy/golem).
2. Per that ruling, add the content entries, or change the spawners to a declared species.
3. Then make species_builder strict for production callers (an unknown kind raises), keeping the lenient path only for named test fixtures, and remove the disclosure lines #1183 added.

## Out of Scope
- Any change to how a species in content perceives; any loosening of the all-species compile preflight.

## Acceptance Criteria
1. No production spawn site passes a kind that is not in content; a source scan pins it.
2. species_builder refuses an unknown kind outside the named fixture allowlist, with a test.
3. Gate worlds hash-equal (flags OFF), plus one flags-ON run showing the bodies build with their own profile.

## Related Tickets
- TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK (PR #1183, review comment 7889279321)
- TCK-20261117-A-WORLD-BOSS-BODY-DECLARES-A-SPECIES (todos, OPEN): OVERLAP on the world_boss half (found 2026-12-21). One pickup does both: whoever takes either ticket delivers world_boss and magical_demonic_entity as content species and closes the other as merged into it.

## Related Docs
- docs/guidelines/intentional_divergences.md 2.210 item (3); docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/entities/checked_builder.py, src/systems/world_systems/generator.py, src/world/boss.py, src/world/calamity.py, tests/unit/**/test_v2entitybuilder_sites_check_senses.py

## Assumptions / Open Questions
- Held under #1093 7609112756 (no todo pickups until M1 closes) unless the owner or lead makes it an M1 item.

## Durable state, lifecycle and clocks
None new.

## Problem
Two production kinds perceive with a fallback that the law reserves for fixtures; one rule is applied two ways (strict elsewhere, lenient in species_builder).

## Approach
Designer ruling first, then content entries, then strict species_builder for production callers.

## Revert Path
Revert the PR; behaviour returns to the #1183 state.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
