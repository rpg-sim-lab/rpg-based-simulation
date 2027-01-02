---
ticket_id: TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS
artifact_type: plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Plan: the HUD shows one creature from lists
Result: press on the number alive, choose a creature, read who it is, what it wants and how it does; a time bar below. Everything shown comes from lists.

## Step 1: lists, forms, theme, one panel for any thing
Folder `viewer/hud/`. Everything is tried with invented lists; no real fact is named in code.
1. Lists, one JSON file each in `viewer/hud/lists/`: `kinds`, `pages`, `facts`, `events` (empty for now), `places`, `words`. One reader checks them: unknown page, fact, form, word or field, a missing one, a double name. Every error names file, row and field; the program shows them and goes on with what is good.
2. A fact row: `value` (name asked of the source), `form`, `of` (a second value, for a bar's full length), `word`, `sentence`, `leave_out` (`missing`, `null`, `never`). No formula, no other condition.
3. Forms, each a small scene with one way in, `show_value(row, values, words)`: `text`, `number`, `bar`, `link` (a name one can open), `links` (rows of names, only the visible ones are made). Each draws known, known-empty and not recorded differently. A form knows nothing about creatures and asks for a change only by a signal `open_asked(thing)`.
4. `ThingPanel`: given a thing, a source and the lists. Draws the thing's pages; fetches nothing else. Two of them can stand side by side.
5. One theme, `viewer/hud/hud_theme.tres`, with variations named by purpose (`panel`, `title`, `value`, `quiet`, `missing`, `bar_good`, `link`). No colour, size or font in code or scene.
6. A test that reads `viewer/hud/**` except the lists and the theme and finds no name from any list, no colour, no size.

## Step 2: places, time bar, number alive, wiring
1. `Hud` (a CanvasLayer) reads `places`: which panel sits where, for a wide and a narrow window (the limit is a value in the list). Nested containers; no fixed positions. Here it decides which thing and source each panel gets; panels do not ask.
2. Time bar: play or pause, step back and on, slower and faster with the speed shown, a slider over the recorded ticks with gaps marked, day and tick, now. It asks the clock; keys and bar always show the same.
3. Number alive, top middle; a press opens the world.
4. Seam to the map: `free_area()` and a signal when it changes; clicks and wheel over a panel do not reach the map; the camera does not move by itself when a panel opens. The key `hide_hud` hides all and gives the whole window back.
5. The HUD updates at most once a frame and only when the picture, the opened thing or the window changed.
6. `main.gd` only makes the HUD and hands it source and state; a new record replaces it completely.

## Step 3: the real lists and the values they need
1. Core, each with tests: `name` ("Human 9"), `goal_kind`, `goal_whom`, `people_thing`, `death_cause`, `death_killer`, `death_tick` of a creature; `living` of the world (things, sorted by kind and id). Deaths are not searched again for each asked value.
2. Lists: creature first view in the design's order with what is recorded today (name, role, people, goal and to whom, health, level); a dead creature: how it died, by whom (a link), when, in place of the goal; world: number alive, change in the last day, who is alive.
3. Words: every raw name a nightly record holds for goals, causes, kinds, jobs and peoples has a plain word in `words`; an unknown one is shown as its plain name without underscores.
4. Page `docs/viewer/hud.md`: how to add a fact, a page, a word; what it costs. Line in the windows page for the new keys and presses.
5. Measured on the nightly record at speed 1 and 16, HUD open and hidden: the HUD costs at most 2 ms a picture on the seats' host, or the number with its cause.

## Moved
Form "line over time": to the world view ticket, where a page first needs it.

## Left out
News, events, pages of detail, pictures, own font, mouse-over sentences (next HUD ticket; the lists carry them already).
