---
status: active
layer: architecture
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering]
---

# Proven ways the viewer builds on

Kept by `viewer-planner`. Rule (rpg-private#2 8308762646): before a part of the viewer is built, its plan names how Godot itself or a well-known project does it, and uses that. Own code only where nothing fits, with the reason written here. A new add-on is asked of the owner first. "Search" marks what comes from a search result's summary and was not tried here.

| Part | Proven way | What we do |
|---|---|---|
| Playing a run back | full pictures at intervals, changes between them, rebuild any moment from the nearest one before ([Unreal replay checkpoints](https://dev.epicgames.com/documentation/unreal-engine/http-streamer-rest-api-for-unreal-engine), [.butter format](https://github.com/NtsFranz/Butter-Replays)) | the same: the review record has a full row every 100 ticks. The viewer keeps the file's bytes and parses the rows (Godot's `JSON`) from the nearest full row when asked, on a worker thread ahead of the clock while playing. A 200 MB record of 800 bodies takes 212 MB opened (all rows parsed would be about 4 GB), at a price: a row takes 3 to 4 ms to read again, so a jump takes up to half a second there. More threads do not read faster (99 rows: 344 ms on one, 374 ms on all six) |
| Parts of the program | small scenes without dependencies, signals up, calls down ([scene organization](https://docs.godotengine.org/en/stable/tutorials/best_practices/scene_organization.html)) | the same. No global objects |
| Panels | Control nodes in [containers](https://docs.godotengine.org/en/stable/tutorials/ui/gui_containers.html), one [theme](https://docs.godotengine.org/en/stable/tutorials/ui/gui_skinning.html) | the same. Buttons, sliders, bars and scrolling are Godot's own controls; a form only wraps one |
| Long lists | a few rows made once and filled again while scrolling ([LazyListBox](https://forum.godotengine.org/t/high-performance-listbox-lazylistbox/122056), search) | that way, small and our own, because lists here have up to some hundred rows; the add-on is the next step if it does not hold |
| Ground of a big map | [TileMapLayer](https://docs.godotengine.org/en/stable/classes/class_tilemaplayer.html): draws in blocks of tiles, reported smooth on 512x512 maps with larger blocks (search) | Own painted squares of 32x32 tiles, painted on `WorkerThreadPool`. Measured against `TileMapLayer` (borders made once as tiles of an atlas, `rendering_quadrant_size` 32) on a made-up world of 640x400 tiles with nine terrains, both painting in the frame: dragging, middle frame 6.4 ms own and 25.1 ms tiles, longest 71 and 126 ms; the tile layers also need the painter's border rules. Software rendering, without a graphics chip: on one, the tile layers may do better |
| Many figures | one picture sheet, drawn in one batch: [MultiMeshInstance2D](https://docs.godotengine.org/en/stable/classes/class_multimeshinstance2d.html) or region draws from one atlas. MultiMesh cannot leave out single figures outside the view and has one texture | Only what is in view is shown, each thing a small scene from a pool, sorted by Godot (`y_sort_enabled`), text as `Label`. Measured on a made-up world of 640x400 tiles with 800 moving bodies (software rendering): 20 pictures a second with everything drawn, 56 to 90 with leaving out and own drawing, 76 to 100 with the scenes at speed 1 and while dragging; at speed 16 the scenes are about a tenth slower than own drawing (30 to 32 against 36 to 41), the time going into GDScript work on all bodies of each new tick. One atlas and MultiMesh are not needed while few things are in view: they shorten drawing, which is not what limits |
| Marks for what is out of view | the place on the screen kept inside a rectangle made smaller by a margin ([forum](https://forum.godotengine.org/t/how-to-position-offscreen-arrow-indicators/13872)) | the same, as controls that take a click |
| What lies under the mouse | `Area2D` with a shape for each thing | the things shown, front first, by the rectangle of their picture: the list in drawing order exists already, and the map needs no physics |
| Lines and bars over time | chart add-ons, both worked on in October 2026: [Easy Charts](https://github.com/fenix-hub/godot-engine.easy-charts) (MIT, widely used), [TauPlot](https://github.com/ze2j/tau-plot) (BSD-3, new, few users) | a small line form is enough for the first world view. When a chart needs axes, a legend or a pointer, try both and ask the owner for one |
| Tests | [gdUnit4](https://github.com/MikeSchulze/gdUnit4) | the same |
| Releases for Windows | Godot's export templates | the same |

Projects to look at before a bigger choice: [Unknown Horizons, Godot port](https://github.com/unknown-horizons/godot-port) (2D settlement world; GPL: read it, copy no code), [godot-open-rts](https://github.com/lampe-games/godot-open-rts) (selection, camera, HUD; MIT).

Not taken: frameworks for behaviour trees, state machines and dialogue. They decide what a creature does; here the simulation decides that.
