---
ticket_id: TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD
artifact_type: test_plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map, performance]
---

# Test plan: the map stays smooth on a much bigger world
| What | Step |
|---|---|
| For each tick of the fixture, reached by steps, jumps forward and back: the same picture as a plain rebuild from the key; an earlier picture stays as it was | 1 |
| Finished actions and number alive equal those of the full way | 1 |
| Things drawn for a view equal the full list cut by a check over all pictures, also those that reach in from outside each edge, at each zoom | 1 |
| Back to front order equals today's, a body before what stands on its line | 1 |
| After moving over the whole world and back the number of nodes is level | 1 |
| Ground: the same picture as before for the fixture and the reference, number of kept squares limited, one come back is the same | 2 |
| Every existing test of reader, feed, gaps and growth unchanged | 3 |
| A damaged tick row in the middle; a store smaller than one key distance | 3 |
| Measured before and after: small world, crowd of 150, made-up 640x400 with 800 bodies, speed 1, 16, dragging, longest jump, memory; HUD open and hidden | 1, 2 |
| A made-up 200 MB record: seconds to open, memory, longest frame, jump to the end | 3 |
