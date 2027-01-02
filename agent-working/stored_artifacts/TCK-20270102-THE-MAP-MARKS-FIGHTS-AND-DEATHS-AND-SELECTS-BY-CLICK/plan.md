---
ticket_id: TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK
artifact_type: plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Plan: marks for fights and deaths, selecting by click
Result: from far away one sees where a fight or death happens, can go there, and can open any creature or building with a click.

## Step 1: marks, edge marks, going there
1. Core: which marks show at a tick, worked out from the record's `fight` and `death` rows only. A fight mark stands from the last blow of its pair for `fight_mark_ticks`, at the victim's tile on the blow's tick; a death mark for `death_mark_ticks`, at the dead body's tile on its tick. Nothing shows in a gap, and no mark of before a gap shows after it. A tile the record does not know gives no mark. It is a pure answer to (record, tick): jumping gives the same as playing.
2. Several on one tile: death before fight, one mark each tile.
3. Map: pictures `icon.event.fight` and `icon.event.death` (stand-ins with different shapes until they are released), 16x16 at one fixed size on the screen in every zoom step (`mark_screen_scale`), above figures and below the HUD. In the far step they are in front of everything else on the map.
4. Out of the free area: a mark at its edge, on the line from the middle to the place, with a small arrow. This is the usual way: the place on the screen, kept inside a rectangle made smaller by a margin. Edge marks are Godot controls under the HUD, so they take their own click. Edge marks that would overlap are joined: nearest first, with a number. At most `edge_marks_most`.
5. `SharedState` gets a request "go to this place" (a signal, no state); the map centres the free area on it. A click on an edge mark uses it. No zoom change, no animation.
6. Place names no longer lie over bodies: names of places stand under the figures.

## Step 2: a click opens, and what is open is marked
1. A press and release without dragging opens what lies under it. Found among the things shown, front first as drawn, by the rectangle of the picture made at least `click_pixels` wide on the screen; bodies before buildings on the same spot. Ground changes nothing. Right of the HUD's panels: they take their own clicks. Own small search instead of Godot's `Area2D`: the list in drawing order is already there and the map needs no physics.
2. Selecting changes only `SharedState`; the camera stays; the map draws from `opened_changed`.
3. Selection ring: at the feet of a creature, corners around a building; white with a dark edge, one screen width in all zoom steps. It moves with the body between two ticks. A creature that is dead or gone keeps it at its last recorded tile. In a building: the building gets it. Unknown place: no ring.
4. Mouse-over: the same at half strength, follows also when the world moves under a still mouse.
5. An opened event: its place is marked with the same corners around its tile. (Events open by tests here; the list comes in the next ticket.)
6. An opened people: every member a thin line at the feet, in every zoom step, also a building with members inside.

## Step 3: which peoples live where
1. One table in the core: people -> colour and dot shape (values from `viewer-designer`), unknown -> grey hollow dot. Map and HUD read it, nobody else holds a colour of a people.
2. The switch is the filter `peoples` of `SharedState`; key P turns it until the HUD has it.
3. On: in the far step the dots take shape and colour of their people; in the other steps a dot stands beside each creature's feet; a building with people inside shows the dot of the most numerous one.
4. A picture in grey is looked at: three shapes must stay apart.

## Left out
Cards, news list, following, a camera that moves by itself, areas coloured as territory.
