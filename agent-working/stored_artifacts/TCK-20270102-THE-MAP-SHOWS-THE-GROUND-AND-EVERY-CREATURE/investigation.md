---
ticket_id: TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map, rendering]
---

# Investigation: the map shows the ground and every creature

- **Worlds.** A real record: 201x101 tiles, 31 to 38 bodies, 6 buildings, 9 resources, 2 places; the nightly world: 161x106, 62 to 100 bodies. Position, building, node and place are `[x, y]` tiles. Place kinds are written in capitals (`CAMP`), `footprint` may be null.
- **Steps.** In one real run (2400 ticks) every change of `position` was at most one tile in each direction (25480 of 25480). So "ordinary step" = at most one tile sideways and one up or down between two neighbouring ticks.
- **In a building** = `lodged_in` holds the id of a building. Outside, no two bodies shared a tile in a nightly run; inside up to 10.
- **Jobs.** The `body` row has `occupation`, which can be null. `hero` has no picture today (the class icons are something else).
- **Pictures** (release rc-0012, 116 files, 0.5 MB): terrain and borders 16x16, buildings 24x24, resources and job marks 16x16, location plate and markers 16x16. Key and alias rules: docs/assets/store_contract.md (name rule, "Names and aliases", "Ground rules shared by every client"). Borders are masks of 1 bit; a fringe shows the neighbour's tile at the same pixels.
- **The web page** (frontend/src/lib/reviewRecord/scene.ts) draws a body at its `position`, leaves out dead ones, draws nothing in a gap, and does not smooth. Smoothing is new here.
- **Engine.** `Image.blit_rect_mask` copies pixels where a mask image is opaque: one call draws one border piece. Images can be read at run time from PNG bytes, without the editor's import. One picture of a whole large world would pass the texture limit, so the ground is made of square pieces.
- **Host.** No graphics card: 1280x720 on llvmpipe gave 60 pictures a second with 1000 plain squares; real tiles and figures are not measured.
