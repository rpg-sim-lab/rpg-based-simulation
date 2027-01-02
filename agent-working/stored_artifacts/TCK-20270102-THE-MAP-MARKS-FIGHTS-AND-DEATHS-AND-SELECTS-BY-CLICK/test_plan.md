---
ticket_id: TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK
artifact_type: test_plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Test plan: marks and selecting
| What | Step |
|---|---|
| Nightly reference: every fight and death mark stands at the tile of victim or dead body on its tick; the count equals the rows; the same by playing, stepping back and jumping | 1 |
| A gap right after a blow or a death; a mark just before the gap is not shown after it; a victim without a known tile | 1 |
| Two fights on one tile, a death on a fight's tile | 1 |
| Edge mark: four sides, four corners, a narrow free area beside an open panel; a place that is just inside has none; joined marks show their number | 1 |
| A click on an edge mark centres the free area on the place and keeps zoom, selection and clock | 1 |
| Same size on the screen at every zoom step | 1 |
| Click on body, building, body before building, covered body, ground, panel; click after a drag opens nothing; zoom 1 with small dots | 2 |
| Selecting leaves the camera; back restores the thing and the ring | 2 |
| Ring while the body walks, goes into a building, dies, is gone; after a jump to before its birth | 2 |
| People open: as many lines as members in view, buildings with members | 2 |
| Every people of the reference has a pair; an unknown one is hollow grey; the filter stays when panels close | 3 |
| Measured: made-up 640x400 with 800 bodies at speed 1, 16 and dragging, before and after; people open; switch on | 1, 2, 3 |
