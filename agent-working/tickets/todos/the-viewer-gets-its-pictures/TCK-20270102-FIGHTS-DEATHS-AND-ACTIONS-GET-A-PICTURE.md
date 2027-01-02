---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-FIGHTS-DEATHS-AND-ACTIONS-GET-A-PICTURE
phase: open
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-FIGHTS-DEATHS-AND-ACTIONS-GET-A-PICTURE

## Title
Fights, deaths and actions get a picture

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
files 30; src 0; layers 1

## Request Summary
Map and HUD share small pictures for what happens and what a creature does. Most are missing, and two that exist also mark places.

## Scope
1. `icon.event.fight` (crossed swords) and `icon.event.death` (skull), from the existing drawings, readable on any ground.
2. Enemy camp: a plain tent. Boss arena: a horned monster head from the front (rpg-private#2 8303922147). The owner sees both before they are used.
3. One picture per kind of running action, `icon.action.<recorded name>`: `harvest_light`, `harvest_heavy`, `pick_up`, `loot` (search a body), `paid_shift` (work for pay), `blow`, `repair` (mend worn gear). The rows of `data/content/actions` are the list; check it again before drawing.
4. Job marks for the 13 roles without one.
5. The other pictures of the HUD list, in its three steps, when they are ordered.

## Out of Scope
Figures; buttons, bars and frames; the font.

## Acceptance Criteria
- 16x16, readable in grey, one object of the setting per picture, recognised by two fresh readers without text; a misread one is drawn again.
- No picture means two things on the map.
- The pictures already released stay pixel-identical, except the two place marks.

## Related Tickets
- TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE (same release if ordered together)
- TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK
- TCK-20270102-THE-MAP-SHOWS-WHAT-A-CREATURE-IS-DOING

## Related Docs
- docs/architecture/visual_asset_foundation_adr.md (D26)
- docs/viewer/viewer_wiring_plan.md (section 4)
- docs/viewer/hud_picture_list.md
- docs/assets/icon_style_guide.md

## Related Stored Artifacts
none yet

## Related Code Areas
visual_assets/catalog/definitions/visual_keys.yaml, visual_assets/icons/, visual_assets/drafts/

## Assumptions / Open Questions
Ordering real art is the owner's word; asset-planner asks. He adopts and releases. Found on 2027-01-02, by eye: 10 objects of the HUD list exist at 16x16, 12 only at 24x24, the rest is missing.
Parked: waits on decision rpg-private#2 8301476395 since 2027-01-02

## Durable state, lifecycle and clocks
sources, adoptions and one release record, written once by the store's own commands; no clock

## Problem
Crossed swords mark an enemy camp and the skull a boss arena today, while the viewer uses both for fights and deaths.

## Approach
New event and action keys; the two place marks become new revisions of their sources.

## Revert Path
Keep the older release pinned in the viewer; releases are never deleted.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
