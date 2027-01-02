---
status: active
layer: architecture
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering, assets]
---

# Live map of the Godot viewer: design of the first version

Kept by `viewer-designer`. Approved by the owner as good enough to start from and open to change (rpg-private#2 8301668278). It says what the watcher sees and does; the order of work is the wiring plan's. It opens no building and orders no art.

Lines marked (proposal) were chosen by the seats and not put to the owner.

## 1. Three zoom steps, one map
| Step | Bodies | Also shown |
|---|---|---|
| Far | dots | fight and death marks first; a switch colours the map by which peoples live where (8301527137) |
| Middle | one figure per species | fight and death marks |
| Near | figure with its job mark above | health bar only when hurt; what the body is doing |

- All steps show the same facts of the same tick; only the amount of detail changes.
- Zoom in whole numbers, so that pixels stay even, and around the point under the mouse. Starting values: far 1x, middle 2x, near 3x and more (proposal).
- Nothing is told by colour alone: peoples also differ by a dot shape or a label (proposal).
- A fact that the record does not carry is left out on the map, never guessed.

## 2. Steering
- The watcher moves and zooms by hand. In the first version the camera never moves by itself and follows nobody (8301573963).
- A fight out of view has a small mark at the screen edge; a click goes there.
- A click on a body or a building selects it. Selecting does not move the camera. The selection stays on a body after its death, until something else is picked.
- Everything in the world is visible. A finished run and a live game look the same.

## 3. Figures and marks
- Figure 16x24: one ground tile wide, foot point on the tile, head above it (picked on 8301609916 from a rough sheet, in colour and in grey). One facing, mirrored for left and right. No animation at first.
- Species gives the figure, the job gives the mark. Both are needed: some worlds have one species only, and about one body in six has no job.
- Each species must be recognisable in grey, without its colour. A body without art gets a visible stand-in.
- The job mark is shown in the near step only. It covers the tile above, so in a crowd it may be limited to some bodies (proposal).
- Fight and death: one 16x16 picture each, shared with the event list of the HUD, always drawn at the same screen size, different by shape, readable on any ground. The edge arrow is drawn by the map (proposal).

## 4. Seam to the HUD (proposal, agreed by both designers)
- Selection is shared state owned by neither side: a body or a place. Mouse-over belongs to the map and shares the id.
- The HUD may have an event or the world open instead. Then nothing is selected on the map; an open event gives the map its place and its moment, and the map marks that place.
- Clock: the HUD has the controls, the map only reads. Filters: the HUD has the switches, the map decides how a filter looks.
- Fixed to a place in the world: map. Fixed to the screen: HUD. The HUD lies on top, can fold away, takes clicks and wheel over its panels first, and tells the map which area is free.
- "Go to" is a request from the HUD to the map. A click on an event goes to its place and its moment; in a live game the HUD then offers "back to now".
- One shared key list.

## 5. Later, not in the first version
Focus on one entity (the camera follows it), an automatic camera, seeing through one creature's eyes, animation, more facings, silhouettes for the far step. The design only keeps room for them.

## 6. Still open
- Several bodies on one tile: no good example found in other games; try it with a real crowded record.
- Figure size in a real crowd: the rough sheet had few bodies.
- Art is missing for every species. Worlds of large plain regions look empty whatever is drawn; that is a matter of the world, not of the viewer.
- What a body is doing, and a job that changes during a run, need the added record fields.

## 7. Sources
[Camera+ for RimWorld](https://github.com/pardeike/CameraPlus) (far marks, labels, edge marks, zoom to the mouse); [Songs of Syx players](https://steamcommunity.com/app/1162750/discussions/2/4637114871638452043/) (middle zoom steps); [WorldBox changelog](https://superworldbox.com/changelog) (follow, battle marks); [spectator interface thesis](https://publications.lib.chalmers.se/records/fulltext/224247/224247.pdf) (show little, when it matters).
