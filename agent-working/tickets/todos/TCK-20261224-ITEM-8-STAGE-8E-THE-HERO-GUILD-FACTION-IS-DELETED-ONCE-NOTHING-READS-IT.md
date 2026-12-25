---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261224-ITEM-8-STAGE-8E-THE-HERO-GUILD-FACTION-IS-DELETED-ONCE-NOTHING-READS-IT
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-ITEM-8-STAGE-8E-THE-HERO-GUILD-FACTION-IS-DELETED-ONCE-NOTHING-READS-IT

## Title
Item 8 stage 8e, after milestone 1: the hero_guild faction and its name mappings are deleted once nothing reads them

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R3

## Estimate
files 25; src about 150 lines; layers 4

## Request Summary
The last stage of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. The owner moved it to after milestone 1 on 2026-12-24 (#1093 8024823309, point 3). It had no ticket. Filed by rpg-planner.

## Scope
As in docs/plans/systemic_world/m1_kernel_spec_item_8.md, section "8e. Deletions", which holds the file list:
1. `Faction.HERO_GUILD`, the `hero_guild` faction and `hero_guild_perspective`, and the name mappings that only fed them.
2. `hero_guild` in the `wild_beast_pack` and `swamp_tribe` lists, with the one test that names it.
3. The `hero_guild: 0.4` tension override in `lifecycle_full_coverage_world`.
4. The five files that build bodies as `Faction.HERO_GUILD` in code, and the `adventurer_hero` archetype's faction.
5. The enum-to-id projection in `identity_resolver.py` (inventory row U-10).

## Out of Scope
- `EntityRole.HERO` and its readers (item 6 stage R3).
- Guild membership and the guild hall (stages 8b and JOIN, done).

## Acceptance Criteria
- Nothing in src, data or config names `hero_guild` as a faction, and a test keeps it so.
- Every world still loads.
- The bodies that belonged to the faction have a named new faction, and the PR body lists them per world: this is the only expected change in play.

## Related Tickets
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE (lists this stage as a known gap)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md

## Related Stored Artifacts
None

## Related Code Areas
- src/core/enums.py
- src/entities/identity_resolver.py
- src/content_semantics/faction.py
- src/worldbuilding/compiler.py
- data/content/social/factions.yaml

## Assumptions / Open Questions
- The spec's line numbers are old: find each site again on main.
- The spec places it after item 7 through R2. R2's food-taboo part merged (#1170); whether the legacy faction bucket still blocks it is read at scoping.

## Durable state, lifecycle and clocks
No new record. An old checkpoint that names the faction needs a load answer at plan time.

## Problem
A faction with almost no members stays in data, and code still builds bodies in it.

## Approach
Move the last members, then delete.

## Revert Path
Revert the PR.

## Implementation Notes
- Known gap until then (from town defence step A): a body still in `hero_guild` does not answer a town's alarm, because #1255 took that faction's relation to `town_council` away.

## Test Summary

## Files Changed

## Completion Summary
