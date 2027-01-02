---
ticket_id: TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE
artifact_type: test_plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map, rendering]
---

# Test plan: the map shows the ground and every creature

gdUnit4 in `viewer/test/art/` and `viewer/test/map/`; `tools/get_art.py` in `tests/tools/`. Tests that need pictures make small ones themselves or are skipped with a message when `viewer/art/export/` is missing; the ground rules are tested without any picture.

**Step 1**
- Every pick, every fringe tile and every map of `ground_test_values.json`; a hash of a long and of a negative tile.
- Names: capitals and spaces, key, alias, neither; a kind that is held back; a manifest of an unknown version; a listed PNG that is missing or damaged.
- Painter with two small one-colour tiles and a mask: the pixels of the edge, of a corner, and a centre that always shows its own terrain; a square at the edge of the world; an unknown terrain.
- get_art: leaves no half result when the export fails; twice gives the same.

**Step 2**
- BodyPlaces: outside, in a building, two on one tile, dead on its tick and the tick after, gap.
- Smoothing: half a tick on an ordinary step; each thing that snaps, one test each; paused gives whole tiles; direction kept after a step straight down.
- A species, a job and a building that nobody knows.
- Every shape in the data file is 16x24 and no two are equal in outline.
- Number of bodies drawn plus bodies counted in buildings = bodies in the picture, at every 50th tick of the shared record.

**Step 3**
- Zoom keeps the tile under the mouse, in all steps, at three points; the world cannot be lost; whole pixels.
- Keys do what the list says; an unknown path, a refused file and a record with problems each show a sentence.
- No camera movement while playing 100 ticks.

Looked at, not tested: the saved pictures of all three steps, day and crowd scenes, a gap.
