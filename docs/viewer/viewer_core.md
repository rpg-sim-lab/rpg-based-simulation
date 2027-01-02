---
status: active
layer: architecture
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering, hud]
---

# The viewer's core: what map and HUD get from it

Code: `viewer/core`. It reads a review record (`docs/observability/review_record.md`) and draws nothing. It has no global state, so two runs can be open beside each other.

## What each class promises
- `RecordReader`: turns a file or bytes into a `RunRecord`, or a message why not. Unknown rows and fields are kept out of the way. Bad lines are counted. Above 60 MB plain it refuses.
- `RecordFeed`: takes a growing file in pieces, cut anywhere. `record` is null until the header is in.
- `RunRecord`: the run as recorded. `problems()` and `gaps()` say what is wrong or missing.
- `PictureBuilder`, `WorldPicture`: every body and field at one tick, that tick's marks, the static world. In a gap `is_gap` is true and there are no bodies.
- `PlayClock`: play, pause, step, speed (1, 2, 4, 8, 16), jump, jump to now. It stays inside the recorded ticks. `part()` is how much of the way from the tick before is done, for smoothing.
- `SharedState`: opened things (a list, today one), back list, filters. The map's selection is the opened creature or building.
- `Source`: ONE run. It owns the record, the clock and the values. `SharedState` is made per source, on its clock.
- `FactValue`: known (also known null) or not recorded. Numbers come through `number()`.

## How a panel or the map gets its values
- Make `Source.new(record)`. Call `source.advance(delta)` each frame, not the clock's `advance`: only then are finished actions shown.
- Listen to `source.picture_changed`. It tells when the shown tick changes, when rows or marks of the shown tick arrive, and when a finished action stops being shown.
- `source.picture()` is the shown tick. `source.value(thing, name, tick)` gives a `FactValue`.

| Thing | Names | Data |
|---|---|---|
| creature | any recorded field | as recorded |
| creature | `action_shown` (shown tick only) | `{action, over}`, or null for none |
| creature | `death` | `Death`, or null while alive |
| creature | `name` | `ThingName`: raw kind and id |
| creature | `role` | the occupation of the body row, or null (`work_kind` says how the engine runs it, not what it is) |
| creature | `goal_kind`, `goal_whom` | the goal's raw `project_kind`, and the creature it is aimed at; null with no goal and when dead |
| creature | `people_thing` | the people as a `Thing`, or null |
| creature | `death_cause`, `death_killer`, `death_tick` | raw hazard where the mark names one, else the cause; `Thing` or null; `DayTick`. All null while alive |
| creature, dead | any recorded field | as on its death tick |
| world | `living` | creatures as `Thing`s, by kind and then id; the same list while nobody comes or goes |
| creature | `kills`, `fights` | list of `Death`, list of `Fight` |
| creature | `heading`, `timeline` | text, list of `{tick, text}`, as on the web page |
| building | any field of the header | as recorded |
| people | `name` | text |
| people, world | `alive`, `alive_change` (over one day) | whole number |
| world | `deaths`, `fights` | lists up to the tick |

Lists hold what was recorded. A death or blow lost in a gap is not in them, so show `record.gaps()` with them. An empty list across a gap is not recorded.

## Keys
`core/data/keys.json` is the one list for map and HUD. `KeyList.read()` gives action name to keycode. The keys in it are a first proposal.

## Settings
- `PlayClock.ticks_per_second`: 5.
- `ActionShown.keep_seconds` (`source.action_shown`): 0.5.
- `Source.ticks_per_day`: 2400, unless the record's header has `ticks_per_day`. No header has it today.

## Not there yet
- No record holds a running action. The core reads a body field `action` holding an object (`action`, `target`, `since_tick`, `until_tick`, `what`); the field name is the core's guess, in `ActionShown.FIELD`.
- Events have no values. The world has only those above.
- Nothing draws, and nothing reads from the server.
- `tools/measure_open.gd` prints time and memory for a record.
