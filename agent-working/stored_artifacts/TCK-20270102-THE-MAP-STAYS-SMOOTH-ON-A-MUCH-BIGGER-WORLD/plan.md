---
ticket_id: TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD
artifact_type: plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map, performance]
---

# Plan: the map stays smooth on a much bigger world
Result: a 640x400 world with 800 creatures plays, drags and jumps as the small one does, and a long record of it opens.

## Step 1: creatures and things
1. A tick is built once: stepping changes one own table, the picture given out is made at the end. A jump makes one copy, not one a tick. What was given out never changes later.
2. What needs a look at every tick passed over (finished actions, number alive, who is alive) uses the rows that changed.
3. Only what reaches into the view is placed: a quick find by tile area for buildings, resources and places, the bodies of the tick by their tile, with a margin as wide as the biggest picture, its mark and label.
4. Each thing in view is a small scene from a pool (figure or picture, mark, count, label), under one parent that Godot sorts by foot line. Look and text change with the tick or zoom; between ticks only the position. This is also where the next ticket puts bars and the press on a creature. Measured against today's own drawing with the same leaving out; if nodes are slower by more than a tenth, own drawing stays and the numbers go into proven_ways.md.
5. Order, dots, labels, marks, pixel snapping and stacks look as before.

## Step 2: the ground
1. Measured on the same world: own squares, and `TileMapLayer` with the tiles and border pieces of an atlas made at the start (layers for pieces over each other). Time to first picture, longest frame while dragging fast, memory. The faster and simpler one is taken; equal means Godot's.
2. What is far from the view is let go; the number kept is a value in `map_looks.json`.
3. No frame over 16 ms because of ground while dragging: if painting stays own, in smaller parts or on Godot's `WorkerThreadPool`.

## Step 3: long records
1. Opening keeps the plain bytes and notes per row where it lies, its type, `seq` and `t`; tick and key rows are parsed when a picture needs them and kept in a limited store. Header, bodies and marks are parsed at once.
2. A damaged tick row is told and treated as loss, as today. Rules for gaps, growing files and packed files stay; the existing tests stay as they are.
3. The limit becomes the recorder's 200 MB and a margin. Opening goes on over several frames with a sentence of how far it is; the window answers.
4. A value that walks the whole record (heading, timeline) is bounded or says so.

## Left out
Overview map, new zoom steps, reading a file straight from disk without unpacking it.
