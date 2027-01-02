---
ticket_id: TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Investigation: marks and selecting
- Nightly record (frontier_living_world, seed 43): 172 blows on 163 ticks, at most 2 on a tick; 41 deaths on 41 ticks. Marks carry no position: `fight` has attacker, victim, damage, outcome; `death` has body, cause, killer. The place comes from the body's row (`BodyTrack.position_at`).
- There: `SharedState` (opened things, back, filters), `Thing`, `Fights`, `DeathIndex`, `Hud.free_area()`, `MapCamera.press/move/release` with a drag threshold, `CellTable`, pooled `ThingNode`, `ObjectLayer.drawn()` in drawing order.
- `BodyTrack.of` walks the whole record; a mark needs one tile at one tick, so the short way only.
- The step for long records changes how rows are kept, not `RunRecord.rows_at`.
- Keeping a mark inside the screen by clamping to a smaller rectangle is what Godot users do ([forum](https://forum.godotengine.org/t/how-to-position-offscreen-arrow-indicators/13872)).
- Key P is free.
