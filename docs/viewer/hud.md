---
status: active
layer: architecture
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering]
---

# Add to the viewer's HUD

What the HUD is meant to be: `docs/viewer/hud_design.md`. What values a thing has: `docs/viewer/viewer_core.md`.

Lists say **what** is shown, forms say **how**, the core works the values out. The lists are JSON files in `viewer/hud/lists/`, one row an object with a `name`. A faulty row is left out and told on screen with its file, row and field.

| List | A row says | Fields |
|---|---|---|
| `facts` | one line of a page | `value` (what is asked of the core), `form`, `of` (a bar's full length), `word` (the label), `leave_out` |
| `pages` | which facts, in which order | `title`, `facts` |
| `kinds` | which pages a kind of thing has | `pages`, `title_value` (what names one thing), `moves` (the buttons of the head: `previous`, `next`, `go_to`) |
| `words` | the text for a key or a raw name of the record | `text` |
| `places` | where a panel sits | `wide`, `narrow`; a panel of one figure also `kind`, `fact` |
| `events` | how each kind of event is told | `sentence` and `sentence_alone` (keys of `words`), `weight` (`big`, `normal`, `small`), `normal_kinds` (kinds that raise small to normal), `picture`, `over` (the word said when the mouse is over its mark), `on_time_bar` (`true` marks a normal one on the time bar; a big one is always marked) |

A `{name}` in an event's sentence is a value of the event (`who`, `whom`, `cause`, `level`). `sentence_alone` is told when one of them is missing, as when nobody did it. `HudTelling` makes the sentence as parts, so that a name in it can be opened; a kind without a row is told by its plain name and its bodies. The news and the opened event show the sentence; the names in it are not yet links there.

## News, opened events, the way back
- `NewsPanel` (`hud/news_panel.gd`) stands at the right: every event up to `clock.watched_until`, newest on top, one button a row with the sentence, day and tick, and the map's picture of the mark where the art has one. An event that began after the shown tick is dimmed. Only the rows in view are made. Scrolled down it keeps the rows being read; at the top new events come in.
- A row's size is its theme variation (`news_big`, `news_normal`, `news_small`, by the event's weight); the constant `units` of a variation says how many units of `news_panel/row_height` it takes (a normal row holds two lines and the time; the big one is at most one and a half times that), and `wheel_units` how many a turn of the wheel moves. The kind and the number of a name are joined by a space no line breaks at (`HudTelling.JOIN`).
- Opening an event (`Hud.open`, from the news or a panel) pauses, jumps to the tick it began and asks the map for its place (`SharedState.open_event`). Zoom does not change; with no known place the map stays.
- The opened event is a kind `event` with ordinary pages and facts: its title is the sentence, and "What led to it" lists earlier events that open in turn. `previous` and `next` go through the events of the creature opened last when it takes part, else of the world.
- Back (the button, or Backspace) returns the opened thing, the tick, and the map's middle when that step moved the map (`SharedState.back`, at most 100 steps). Close is not a step back.

`leave_out`: `missing` hides the line when the value is not recorded, `null` when it is known to be empty, `both` in either case, `never` (default) shows it always.

## An opened building
Its title is the word of its `kind` (without a word, the plain name). Its one page lists who is inside at the shown tick, the living bodies whose `lodged_in` is the building, each a link; nobody is a quiet "none".

## Time bar and mouse-over
- The bar (`hud/time_bar.gd`) marks the gaps of the record and, up to `clock.watched_until`, the events: every big one, and a normal one whose row has `on_time_bar`. Nothing after that tick is marked. Size and colours are theme values of `bar_panel` (`mark_width`, `mark_height`, `mark_big`, `mark_normal`).
- `Now` goes to `clock.watched_until` when one went back, else, in a growing file, to its newest tick. The key End goes to the end.
- Mouse-over is Godot's own tooltip. A fact says its row's `sentence` (a key of `words`) with the exact number; a fact without one, or whose value is not known, shows none. A news row says its sentence with day and tick; a mark at the edge of the map says the `over` word of its kind of event.

## How to add
| What | Do | Cost |
|---|---|---|
| A fact | a row in `facts`, its name in a page, its label in `words` | lists only, when the core has the value |
| A value the core has not | work it out in `viewer/core/derived/`, answer for it in `Source.value`, with its status; test it | one function and its test |
| A page | a row in `pages`, its name in a kind, its title in `words`; a button appears with the second page | lists only |
| A word | a row in `words` named as the record writes it; without one the plain name is shown | one row |
| A form | a scene in `viewer/hud/forms/` with the nodes `Word`, `Status`, `Shown`, a script extending `HudForm`, a row in `HudForms.SCENES` | one scene, one script |
| A panel | a scene in `viewer/hud/`, an entry in `Hud.panels`, its name in `HudLists.PANELS`, a row in `places` | one scene, a few lines of `hud.gd` |

Colours, sizes and fonts are only in `viewer/hud/hud_theme.tres`. A test fails when code or a scene names a fact, a colour or a size.

## Check it
- `viewer/tools/count_record.gd <record>` holds the first page of ten creatures against the file and names raw names that have no word.
- `viewer/tools/save_picture.gd` saves a picture with things opened one after the other (`creature:39`, `event:<id>`) and, with `back=<tick>`, goes back in time after that; `over=<x>,<y>` rests the mouse there until its tooltip shows. It prints the ids of the big events in the news.
- `viewer/tools/measure_map.gd <record> hud` times pictures with the HUD hidden and shown.
