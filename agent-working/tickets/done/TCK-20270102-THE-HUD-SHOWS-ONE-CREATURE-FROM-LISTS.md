---
status: historical
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS
phase: done
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS

## Title
The HUD shows one creature, built from lists

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 16; src 0; layers 1

## Request Summary
The frame of the HUD and its first opened thing. The owner's condition: it can be extended and changed later without a rebuild (rpg-private#2 8303506388).

## Scope
1. The six lists as data files: kinds of things, pages, facts, events, places, words. An error in a list is told by name when the program starts.
2. The first forms: text, number, bar, a name to open, rows of names (the line over time moved to the world view ticket, which needs it first; a word stands for a picture); each a small scene of its own.
3. The places on the screen for a wide and a narrow window; one key hides all; the HUD tells the map which area is free and takes clicks over its panels first.
4. One theme, named by purpose.
5. The time bar: play, pause, step, speed, jump, now.
6. The opened creature, first view, with what the record has today, in the order of section 3; a dead creature shows how it died. Number alive on top.

## Out of Scope
News, events, world view, detail pages, real pictures (a word stands in), a font with its own licence.

## Acceptance Criteria
- Proofs 1, 2, 4, 6 (first half), 7, 8, 9 and 10 of section 6 are tests, with invented facts and lists.
- No panel or form holds the name of a fact, event or kind, a colour or a size; a check finds none (section 5, F4 to F6).
- A panel is given its thing and its source and fetches nothing itself (F1); each value is drawn with its status (F1a).
- At 1280x720 and on a narrow window no text is cut and no panel covers another; looked at in the virtual screen.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN (before this one)

## Related Docs
- docs/viewer/hud_design.md (section numbers below are its)
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS/ (investigation, plan, test_plan)

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Places and theme belong here, because later they are expensive. It needs the core only; the map may be built before or after it. Opened by the owner with the rest of the epic (rpg-private#2 8308283125). Until the map takes clicks, a creature is opened from a page "who is alive".

## Durable state, lifecycle and clocks
none saved.

## Problem
A HUD with its facts and places written into the panels must be touched everywhere for each wish; the approved throwaway page showed it.

## Approach
Lists say what is shown, a few forms say how, the core works out every value.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

All 3 steps are built: lists, forms, theme and one panel; places, time bar, number alive and wiring; the real lists and the values they need.
- Step 3: core values in `viewer/core/derived/` (`creature_values.gd`, `death_index.gd`). Role is `occupation`; `work_kind` only holds how the engine runs a body. A dead creature keeps the fields of its death tick. Two new forms, `change` and `when`. A people link opens a panel with the name only.
- The opened panel is as tall as its page by Godot's `Control.custom_maximum_size`; `SCROLL_MODE_MAXIMIZE_FIRST` grew past the window.
- The six lists are JSON arrays in `viewer/hud/lists/`; events is empty. `HudLists.read()` gives typed rows (`HudRows`) and `errors`, one sentence each with file, row and field; the program shows them with its other sentences.
- `Hud` (`hud/hud.tscn`) is made in `RunParts`; containers lay out the parts left, right, top, bottom and the free middle. `hud.panels` maps a panel name of the places list to its node; `free_area()` and `free_area_changed` are the seam to the map.
- Places rows: `name`, `wide`, `narrow`; a one-figure panel also `kind`, `fact`; the row `window` holds `narrow_under`. The only thing of its kind has the id null (`Thing.new(Thing.WORLD, null)`).
- A control that takes the mouse keeps a press from the map; for the wheel Godot also needs `mouse_force_pass_scroll_events` off and, on a ScrollContainer, `MOUSE_FILTER_STOP`.
- The time bar reads the clock every frame (the clock tells no change of speed, a growing file no new end); the panels are drawn again only after a signal.
- The HUD's layout is sorted at once after opening, so that the first centring uses the free area.
- `HudForms` is the one table from form name to scene. Forms get values (`FormValues`), never the source.
- `ThingPanel.show_thing(thing, source, lists)`, `refresh()`, signal `open_asked`. It draws one page at a time. The source is a `PanelSource` (a `Source` at its shown tick).
- A link's value is a `Thing`; the kind row's `title_value` names a thing.
- `leave_out`: `missing` leaves out what is not recorded, `null` what is known to be empty, `never` (default) nothing.

## Test Summary
Godot tests, whole viewer project: 166 of 166 pass. `viewer/test/hud/`: proofs 1, 2, 4, 7, 8, 9 and 10, the first half of 6, and the rows of the test plan.

Nightly record (`frontier_living_world__s43`, too big for the repository), by hand with `viewer/tools/count_record.gd`: the first page of ten creatures at ticks n/10, n/2 and n reads as counted straight from the file, 30 pages, 0 differ; no raw name of kind, occupation, cause or goal (goals sampled every 20th tick) is without a word. The same count runs as a test on the fixture.

HUD cost (`viewer/tools/measure_map.gd <record> hud`, 1280x720, zoom 3, software rendering on the seats' host, two rounds of two runs): HUD open less hidden is -0.3 to 4.1 ms a picture, median about 2 ms for a creature and for the world; hidden alone varies 9.9 to 12.7 ms, so the noise is as large as the limit. Drawing the values anew takes 0.3 to 2 ms a changed tick; the rest is drawing the panels without a graphics chip.

Pictures with the nightly record looked at (`viewer/reports/s3_*.png`): living creature 1280x720, dead creature and world 900x700, world 1920x1080: no text cut, no panel over another.

## Files Changed
- `viewer/hud/**` (new)
- `viewer/test/hud/**` (new)
- `viewer/tools/save_panel_picture.gd` (new)
- `viewer/main.gd`, `viewer/start/run_parts.gd`, `viewer/start/open_screen.gd`, `viewer/map/map_camera.gd`
- `viewer/tools/save_picture.gd`, `viewer/tools/play_film.gd`, `viewer/test/map/main_test.gd`, `docs/viewer/map.md`
- `viewer/core/derived/**`, `viewer/core/source.gd`, `viewer/tools/count_record.gd`, `viewer/tools/creature_texts.gd`, `viewer/tools/measure_map.gd`
- `docs/viewer/hud.md` (new), `docs/viewer/viewer_core.md`, `docs/viewer/viewer_on_windows.md`

## Completion Summary
The HUD shows one creature, the time bar and the number alive, all from lists; facts can be added, moved and taken away without touching a panel.

- Known gap: Drawing the HUD costs about 2 ms a picture with software rendering, 3 ms at speed 16; not followed further now (rpg-private#2 8311329370).
