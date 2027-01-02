---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE

## Title
The first creatures get a figure

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 30; src 0; layers 1

## Request Summary
No species has a figure; the viewer draws stand-ins. Nine species cover every run record that was read.

## Scope
1. First six, from `frontier_living_world`: human, goblin, wolf, spider, undead, small_plant_eater. Then orc, elf, spirit.
2. Keys `figure.<species>`, 16x24, foot point as pivot, one facing, still.
3. In the same registry change: English names for the 23 terrains, the alias `guild_hall` (after a check of the picture), the comment that calls the aliases registry-only.
4. One draft set, a blind check, the owner's review, a new release.

## Out of Scope
Animation, more facings, held weapons, the other five species, the small heads for the HUD.

## Acceptance Criteria
- Each species is recognised in grey, without its colour, by two fresh readers; a misread one is drawn again.
- All are seen side by side on real ground before the owner is asked.
- The pictures already released stay pixel-identical in the new release.

## Related Tickets
- TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES (before this one)
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (reads the result)
- overlap scan: 2 hits, none duplicate (one adds record fields, one is about movement at a door)

## Related Docs
- docs/architecture/visual_asset_foundation_adr.md (D26)
- docs/viewer/viewer_wiring_plan.md (section 4)
- docs/viewer/live_map_design.md (section 3)
- docs/assets/icon_style_guide.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE/

## Related Code Areas
visual_assets/catalog/definitions/visual_keys.yaml, visual_assets/drafts/

## Assumptions / Open Questions
Ordering real art is the owner's word; asset-planner asks. He adopts and releases.
Opened by the owner: rpg-private#2 8305883974 (drafts), 8306357419 (look approved).

## Durable state, lifecycle and clocks
sources, adoptions and one release record, written once by the store's own commands; no clock

## Problem
Without figures a watcher cannot tell a wolf from a goblin at a glance.

## Approach
Draw with the Aseprite tools as a draft set; the species is the main picture because about one body in six has no job.

## Revert Path
Keep the older release pinned in the viewer; releases are never deleted.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
