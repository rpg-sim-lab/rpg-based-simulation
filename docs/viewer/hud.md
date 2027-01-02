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
| `kinds` | which pages a kind of thing has | `pages`, `title_value` (what names one thing) |
| `words` | the text for a key or a raw name of the record | `text` |
| `places` | where a panel sits | `wide`, `narrow`; a panel of one figure also `kind`, `fact` |
| `events` | how each kind of event is told | `sentence` and `sentence_alone` (keys of `words`), `weight` (`big`, `normal`, `small`), `normal_kinds` (kinds that raise small to normal), `picture` |

A `{name}` in an event's sentence is a value of the event (`who`, `whom`, `cause`, `level`). `sentence_alone` is told when one of them is missing, as when nobody did it. `HudTelling` makes the sentence as parts, so that a name in it can be opened; a kind without a row is told by its plain name and its bodies. No panel shows them yet.

`leave_out`: `missing` hides the line when the value is not recorded, `null` when it is known to be empty, `both` in either case, `never` (default) shows it always.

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
- `viewer/tools/save_picture.gd` saves a picture with a thing opened.
- `viewer/tools/measure_map.gd <record> hud` times pictures with the HUD hidden and shown.
