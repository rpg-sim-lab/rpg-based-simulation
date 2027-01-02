---
status: active
layer: architecture
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# Investigation: the same ground in both clients

- A variant of a ground tile is picked by hash over `<key>|<x>|<y>|<seed>`, seed 1, over the declared values in their order. The key is the TARGET key of an alias. Nothing of the world goes in but the terrain and the cell, so the owner's rule holds by construction.
- A border piece is picked by the same hash over `border:<mask key>:<number>:<turn>|<x>|<y>|<seed>`, where the number is the old tile number of the higher neighbour. Names alone would give other pieces: the number has to travel in the data.
- A fringe shows the neighbour's tile in the variant picked for THE CELL ITSELF (`tileAt(neighbour, x, y)` in `borderRender.ts`), not the variant of the neighbour's own cell.
- Order and hard-edged terrains are written in `docs/assets/pilot_terrain_m5_criteria.md` (AM5-B); a web test already compares page and code. The web map has 23 terrains; the registry has the same 23, plus three aliases.
- Files outside the store and drawing folders are not part of the guarded set of the Aseprite proof.
