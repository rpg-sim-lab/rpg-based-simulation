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
- `RecordReader`: turns a file or bytes into a `RunRecord`, or a message why not. Unknown rows and fields are kept out of the way. Bad lines are counted. Above 210 MB plain it refuses (the recorder ends a file at 200 MB). With a `ReadingWatch` it says how far it is and can be stopped.
- `RecordFeed`: takes a growing file in pieces, cut anywhere. `record` is null until the header is in.
- `RunRecord`: the run as recorded. `problems()` and `gaps()` say what is wrong or missing. It keeps the file's bytes once; of a key or change row only where it lies. Every row is parsed and checked once at opening, so damage is found then. `rows_at` is the only way to the rows: it parses them again and keeps the last `rows_kept` ticks. `read_ahead` does that on a worker thread for ticks to come.
- `PictureBuilder`, `WorldPicture`: every body and field at one tick, that tick's marks, the static world. In a gap `is_gap` is true and there are no bodies.
- `PlayClock`: play, pause, step, speed (1, 2, 4, 8, 16), jump, jump to now. It stays inside the recorded ticks. `watched_until` is the newest tick ever shown. `part()` is how much of the way from the tick before is done, for smoothing.
- `Tally` (`record.tally`): noted from each row as it is taken, so the record is never read whole again: the number alive (`alive(record, tick, people)`, not recorded in a gap) and its course by tick, the people of each body by tick (`people_of(id, tick)`, also of the dead), `level_changes` and `peoples_gone`. A change across a gap is no change.
- `PeoplesValues`: how the world and its peoples do, from the tally and the events only (below). A result is kept while tick and revision are the same.
- `Events` (`source.events`): what happened, worked out from the marks and the tally. `WorldEvent` kinds: `birth`, `risen` (rose from the dead: `who` the new body, `whom` the one it was), `arrived` (any other or unknown way of coming), `fight`, `level_up`, `death`, `people_gone`. Blows of one pair are one fight (`Fights`) while no more than 15 ticks lie between two of them (`Fights.QUIET_TICKS_THAT_END_A_FIGHT`; not the web page's 3, which the body timeline alone keeps, `Moments.WEB_PAGE_QUIET_TICKS`). A fight that ends in a death is, from the death's tick on, that death. Its id is `kind/tick/bodies`, the same for a finished and a growing file.
- `SharedState`: opened things (a list, today one), back list, filters. `open_event(event, began, place)` opens an event: it remembers what was left (also "nothing open") with the tick and the map's middle (`map_middle`, set by the program), pauses, jumps and asks for the place. `back()` returns those; the middle comes back by the signal `return_asked`, only when that step moved the map. The list holds at most `STEPS_KEPT` steps. The map's selection is the opened creature or building. The filter `peoples` (`SharedState.PEOPLES`, off when unset) colours the map by which peoples live where.
- `Source`: ONE run. It owns the record, the clock and the values. `SharedState` is made per source, on its clock.
- `FactValue`: known (also known null) or not recorded. Numbers come through `number()`.

## How a panel or the map gets its values
- Make `Source.new(record)`. Call `source.advance(delta)` each frame, not the clock's `advance`: only then are finished actions shown.
- `ShownMarks.new(record, fight_ticks, death_ticks).at(tick)`: the fight and death marks to show at a tick, as `{kind, tile, tick}`, at most one a tile (a death before a fight). A fight mark stands from the last blow of its pair at the victim's tile, a death mark at the dead body's tile; a gap shows none and ends those before it.
- `shared.go_to(tile)` asks for a place to be shown. It is a request, not state; the program answers by moving the camera only.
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
| building | `inside` | the living bodies whose `lodged_in` is the building at that tick, as `Thing`s, by kind and then id |
| building | any field of the header | as recorded |
| people | `name` | text |
| people, world | `alive`, `alive_change` (over one day; in a record shorter than a day from its first tick, with `since`) | whole number |
| people | `long_gone` (no living member for longer than a day) | true or false |
| people, world | `alive_line` | `NumberLine`: `from`, `to`, the `ticks` the number changes on with its `values`, and the `gaps`, all up to the tick |
| people | `born`, `joined`, `died` (within the day) | whole number |
| people | `lately` (the deaths of the day) | death events as `Thing`s, the newest first |
| people | `death_causes` (of the deaths of the day) | `{cause, count}`, the most first; `cause` is the record's name, or null |
| people | `members` | the living members as `Thing`s: highest level first, then most full health, then id |
| world | `peoples` | every people that had a living member up to the tick, as `Thing`s, in the order of their `alive_change` (the largest loss first; not recorded counts as none), then the larger, then by id; `long_gone` ones last. With `since` in a record shorter than a day |
| world | `death_causes` | as of a people, of all deaths up to the tick |
| world | `killers` | `{killer, victim, count}` of all deaths up to the tick that name a killer, the most first; a side is the people as a `Thing`, or, for a body without one, its kind as text (null when unknown) |
| world | `deaths`, `fights` | lists up to the tick |
| world, creature | `events` | events up to the tick as `Thing`s, in order; of a creature those it takes part in |
| event | `event_kind`, `began`, `place`, `bodies` | text, `DayTick` it began, tile, creatures it is about |
| event | `who`, `whom` | `Thing` or null (`who` of `people_gone` is the people); `who` is not recorded where a death's mark names no killer field |
| event | `cause` (death), `level` (level up) | raw text, whole number |
| event | `blows`, `damage` (with blows) | whole number, attacker id to damage |
| event | `led_to` | at most three events of the day before: of the same two, then of the one it happened to, then of the one who did it; in order of time |
| event | `weight` | `big`, `normal` or `small`, by `source.event_rules` (kind to `{weight, normal_kinds}`); without them `normal` |

A day ends at the asked tick and is `ticks_per_day` long: what happened after `tick - ticks_per_day`. For a record shorter than that, the values of the day count what came after the first recorded tick (bodies there at it are not born), and `FactValue.since` is that tick; else it is null. A count of none is not recorded when a gap lies within the day.

A body in an event is of the people it had on the event's tick. `born` are births, `joined` are risen and arrived bodies. So the number a day before plus born plus joined minus died is the number now, except for what these do not explain: a living body that changes its people, one that is removed (`gone`) without a death, one that appears without an arrival mark, and what a gap hides. In the nightly record of the trials nothing was left unexplained at the three ticks the test looks at.

`source.event_beside(event, by, body, tick)` gives the event `by` places on, of `body` when that one takes part, else of the world. `source.event_moment(thing, tick)` gives `[began, place]` of an event and `source.place_of(thing, tick)` the tile of a thing, or null.

`Events` keeps the last four cuts it made (the HUD asks as of `watched_until`, others as of the shown tick) and finds an event by id without walking the list.

Lists hold what was recorded. A death or blow lost in a gap is not in them, so show `record.gaps()` with them. An empty list across a gap is not recorded.

## What walks the whole record
Rows are parsed when asked for, so a value that goes through all ticks parses all of them. Measured on the seats' host, software rendering. Nightly record: 7201 ticks, 69 bodies. Long record: made up, 200 MB, 8739 ticks, 800 bodies.

| Value | What it reads | Nightly | Long record |
|---|---|---|---|
| `timeline` (through `Moments.of`, `BodyTrack.of`) | every row | 0.9 s | about 50 s (from 500 ticks: 2.9 s) |
| `heading` | rows up to the body's first | small for a body there from the start; all rows for one never recorded | the same |
| `deaths`, `kills`, `fights` | the marks; for a death the rows back to where the body last stood | 54 ms for all 41 deaths | not measured |

No page shows `timeline`, `heading`, `kills` or `fights` yet.

## Keys
`core/data/keys.json` is the one list for map and HUD. `KeyList.read()` gives action name to keycode. The keys in it are a first proposal.

## Settings
- `PlayClock.ticks_per_second`: 5.
- `ActionShown.keep_seconds` (`source.action_shown`): 0.5.
- `Source.ticks_per_day`: 2400, unless the record's header has `ticks_per_day`. No header has it today.
- `RunRecord.rows_kept`: 250 ticks; at least two distances between keys. About 0.9 MB a tick with 800 bodies.
- `RecordReader.MAX_PLAIN_BYTES`: 210 MB. `RecordTail.AT_ONCE_BYTES`: 8 MB, above which a file is read beside the frames.
- `Source.AHEAD_TICKS`: 32 ticks read ahead while playing.

## Not there yet
- No record holds a running action. The core reads a body field `action` holding an object (`action`, `target`, `since_tick`, `until_tick`, `what`); the field name is the core's guess, in `ActionShown.FIELD`.
- The world has only the values above; the HUD shows them on the world's two pages and on a people's page (`docs/viewer/hud.md`).
- Nothing draws, and nothing reads from the server.
- `tools/measure_open.gd` prints time and memory for a record; `tools/measure_long.gd` the opening in the program, jumps and frame rates, also for a made-up record of 200 MB.
