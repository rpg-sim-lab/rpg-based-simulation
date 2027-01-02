---
ticket_id: TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map, performance]
---

# Investigation: the map on a much bigger world
- Cost is all bodies, not those in view (numbers: ticket, Problem). `MapView.refresh` runs every frame while playing: `BodyPlaces.of` goes over all ids and asks the tick before for two values each, `BodyLooks.entries` makes a dictionary per body and sorts, `ObjectLayer._draw` merges with all buildings and resources and records every draw again.
- A view of 1280x720 shows 80x45 tiles at the smallest zoom: about one seventieth of 640x400. With 800 bodies spread out some ten to hundred are in view. So leaving out comes first; drawing many at once (MultiMesh) only matters for crowds.
- `PictureBuilder._step` copies the table of all bodies for each tick it passes, also on a jump of up to 100 ticks. `ActionShown.follow` and the HUD's number alive go over all bodies per tick.
- `GroundPainter` paints 32x32 tiles in one go on the main thread; squares are never let go: 640x400 tiles are 250 squares of 1 MB each.
- The nightly record: 7,200 ticks, up to 69 bodies, 4.6 MB plain, 91 MB in memory, about twenty times the text. 800 bodies over the same time are about 70 MB plain. The recorder stops at 200 MB (`config/simulation_quality/review_record.yaml`). Opened as today that would need about 4 GB: the limit cannot just be raised.
- Ways of others: docs/viewer/proven_ways.md. Godot sorts sprites from back to front itself (`y_sort_enabled`) and keeps nodes drawn without running script; a replay reads the part it needs from the nearest full picture.
