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
| Near | figure, with its running action or its job mark above | health bar only when hurt; readiness bar in a fight (8302590604) |

- Near step, under the feet (details: proposal): two thin bars. Health, only when hurt; below it readiness, only from a blow until it is full again. The readiness bar stands still while another action runs, so it can stay visible after the fight. They differ by place and thickness, not only by colour, and are drawn over the figures, so that a body standing in front does not hide them.
- Near step, above the head (details: proposal): one place for one picture. A running action shows its picture with a small bar from its start to its planned end; otherwise the job mark stands there. A blow with a start and an end in the record is shown the same way, its picture mirrored to the side of the target; the hit shows when the record says that it lands, also if that is not the end of the bar. An action that is broken off simply disappears.
- Short actions (a blow lasted 6 ticks in one run) end before one can read them. While the clock plays, a finished action's picture therefore stays for about half a second of real time, faded and without its bar, so that it reads as over; a new action or the body's death replaces it at once. Paused or stepping, the map shows exactly the tick (proposal; the same rule in the HUD).
- No running action in the record: no picture. Walking and waiting get none.
- All steps show the same facts of the same tick; only the amount of detail changes.
- Zoom in whole numbers, so that pixels stay even, and around the point under the mouse. Starting values: far 1x, middle 2x, near 3x and more (proposal).
- Nothing is told by colour alone: each people has a colour AND a dot shape (proposal). One shared table, read by the map and by the legend in the HUD. The game data has 17 peoples, too many for 17 clear colours, so the pairs come from 6 colours that stay apart for colour-blind eyes (no green, because of the ground) and 3 shapes: round, square, diamond; all with a dark outline. Peoples that often meet get different colours, not only different shapes. A people has the same pair in every world; one that is missing in the table gets a grey hollow dot.
- The switch for the peoples is one on/off state in the core; its place is the HUD's world view, and it stays on until it is switched off.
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
- The job mark is shown in the near step only. It covers the tile above, so in a crowd it may be limited to some bodies (proposal). While an action runs, the job is read in the HUD after a click.
- Bodies inside a building are not drawn on it; the building shows their number, and a click on it lists them in the HUD (proposal).
- Fight and death: one 16x16 picture each, shared with the event list of the HUD, always drawn at the same screen size, different by shape, readable on any ground. The edge arrow is drawn by the map (proposal).
- Crossed swords mean only a fight, the skull only a death. The catalog also uses these two pictures for an enemy camp and a boss arena (and, by alias, camp and lair). Those two places get new pictures later (8303922147): a plain tent for the camp, a horned monster head from the front for the arena; the owner sees both before they are used. Until then the map shows the empty location plate and the place's name.

## 4. Seam to the HUD (proposal, agreed by both designers)
- Selection is shared state owned by neither side: a body or a place. Mouse-over belongs to the map and shares the id.
- The HUD may have an event, a people or the world open instead. Then nothing is selected on the map. An open event gives the map its place and its moment, and the map marks that place. An open people gives the map its members: each gets a thin member mark in every zoom step, and a building with members inside gets it too. The member mark looks different from the selection ring, which stays for the one selected body or place.
- Clock: the HUD has the controls, the map only reads. Filters: the HUD has the switches, the map decides how a filter looks.
- Fixed to a place in the world: map. Fixed to the screen: HUD. The HUD lies on top, can fold away, takes clicks and wheel over its panels first, and tells the map which area is free.
- "Go to" is a request from the HUD to the map. A click on an event goes to its place and its moment; in a live game the HUD then offers "back to now".
- One shared key list.

## 5. Later, not in the first version
Focus on one entity (the camera follows it), an automatic camera, seeing through one creature's eyes, animation, more facings, silhouettes for the far step. The design only keeps room for them.

Later plan, noted only (rpg-private#2 8311329370): a more modern look. What makes the first version look old, as material for that plan:
- Possible in Godot with few new pictures: a soft shadow under each thing, light by time of day and lights at night, a calmer ground (less contrast, more variants, large soft patches), soft borders between terrains, slight movement of plants and water, a short smooth zoom.
- Needs new pictures: walking figures, houses instead of signs for buildings.
- The map is drawn in layers, so that the style can change without a rebuild.

## 6. Still open
- Crowds: in one full nightly run (frontier_living_world, seed 45, 7200 ticks, sampled every 50 ticks; measured by viewer-planner) no two bodies shared a tile outside, and up to 10 were inside one building. Other worlds are not measured; if two bodies do share a tile outside, show one figure and a number.
- In the same run a body stood directly behind another in 8 of 100 cases, so that the head of the front one covers its feet. Judge it in the first running version.
- Art is missing for every species. Worlds of large plain regions look empty whatever is drawn; that is a matter of the world, not of the viewer.
- Readiness, what a body is doing, and a job that changes during a run, need the added record fields.

## 7. Sources
[Camera+ for RimWorld](https://github.com/pardeike/CameraPlus) (far marks, labels, edge marks, zoom to the mouse); [Songs of Syx players](https://steamcommunity.com/app/1162750/discussions/2/4637114871638452043/) (middle zoom steps); [WorldBox changelog](https://superworldbox.com/changelog) (follow, battle marks); [spectator interface thesis](https://publications.lib.chalmers.se/records/fulltext/224247/224247.pdf) (show little, when it matters).
