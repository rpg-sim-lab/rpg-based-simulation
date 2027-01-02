---
status: historical
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK
phase: done
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK

## Title
The HUD tells what happened and leads back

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
files 9; src 0; layers 1

## Request Summary
The news, the opened event, links between things, back and go to.

## Scope
1. News with three weights from the list of events: big, normal, small. A fight that ends in a death is that death's row; many blows are one fight.
2. The opened event: who, what, whom, when, and up to three events of the last day that led to it. Opening it pauses and moves the map and the clock; opening anything else never moves the map.
3. Every name is a link; back restores the thing and its time; pages of one thing are no step.
4. Previous and next event: of the creature last opened when it has one, else of the world.
5. Nothing gives away what was not watched yet: no marks ahead on the time bar; going back keeps later news visible but dimmed.
6. Mouse-over, built as `on focus`: the word, the exact number, the full sentence.

## Out of Scope
World view, filters of the news that reach the map, messages that interrupt.

## Acceptance Criteria
- Proof 3 of section 6 is a test.
- No panel or form holds the name of a fact, event or kind, a colour or a size; a check finds none (section 5, F4 to F6).
- On a nightly record: each death of the record is one row, with its killer where the record names one; no blow is a row of its own.
- From a killer to the victim and back gives the same thing, page and tick.
- Fights, causes and weights are named values of the core with tests of their own.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS (before this one)
- TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK (shares the fight and death marks and `go to`)

## Related Docs
- docs/viewer/hud_design.md (section numbers below are its)
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK/

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Which kinds count as normal is a row in a list, because other worlds have other kinds.

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
Thousands of rows in a record; a watcher wants the about 130 that matter.

## Approach
The fight rule of the web page (quiet ticks that end a fight) is taken over, with its tests.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes
- Step 1, the core knows the events. `Tally` notes alive, people and level while each row is taken; `Events` works the events out of the marks and the tally; `Source` gives them as things with values.
- A death by a fight takes the fight's blows and damage; the fight is hidden from the death's tick, so each death is one row.
- Arrivals go by the mark's `how.kind`: `birth`, `risen` (`who` the new body, `whom` its `original_body`), else `arrived`.
- Ids are `kind/tick/bodies`. Weight rules are handed to `Source.event_rules` as data and only raise small to normal.
- The lists say how an event is told: `events.json` (sentence, sentence alone, weight, normal kinds, picture), its words, a word per raw cause. `HudTelling` makes the sentence as text and link parts; `Hud` hands the weight rules to the source. No panel yet.
- Step 2, news, opened event, way back. `NewsPanel` lists the events known at `watched_until` and makes only the rows in view; a big row is two row heights.
- `SharedState.open_event` remembers what was left (also nothing) with tick and map middle, pauses, jumps and asks for the place; `back()` returns them, at most 100 steps.
- An opened event is a kind with ordinary pages and facts; the head's buttons come from the kinds field `moves`.
- The event value "tick" is now "began" (a fact value named "tick" tripped the code test). `Events` keeps four cuts and finds by id; `weight` no longer errors on a body with no kind.
- Step 3. A fight is over after 15 quiet ticks (the web page's 3 stays only for the timeline, `WEB_PAGE_QUIET_TICKS`). Kind and number of a name never break apart. News rows are counted in units of 14 px (big 6, normal 5, small 5; a wheel turn 5).
- The time bar marks big events, and normal ones whose row says `on_time_bar`, up to `watched_until`. `Now` leads back to it; in a growing file with nothing to go back to, to its newest tick. The part of the slider after it is not made quieter.
- Mouse-over is Godot's tooltip from the lists (facts, news rows, marks at the edge), with an opaque theme panel.
- An opened building shows its kind's word and who is inside (`inside`, by `lodged_in`). Names inside the news sentences are still not links.

## Test Summary
- `test/core/events_test.gd` 14 of 14, `test/map` 82 of 82, `test/hud` 48 of 48, every script loads 1 of 1.
- Nightly record: 198 events; 41 deaths (25 ended a fight), 116 fights, 13 births, 1 risen, 0 arrived, 25 level ups, 2 peoples gone.
- Step 2: `test/core` 98 of 98, `test/hud` 56 of 56, `test/map` 87 of 87. `test/art` not run. No speed or memory measurement.
- Pictures looked at (`viewer/reports/news`, nightly record, not in git): `busy_wide`, `busy_narrow`, `opened_death`, `opened_killer`, `went_back` (dimmed rows); the died-out people is the big row. Placing the bodies took 2.1 to 5.4 ms a tick over these runs.
- Step 3: `test/core` 98 of 98 (file by file), `test/hud` 66 of 66, `test/map` 87 of 87, every script loads 1 of 1. `test/art` not run. No speed or memory measurement.
- Nightly record with 15 quiet ticks: 135 events; 41 deaths (25 ended a fight), 53 fights (was 116), 13 births, 1 risen, 0 arrived, 25 level ups, 2 peoples gone.
- Pictures looked at (`viewer/reports/news3`, nightly record, not in git): `news_at_3000`, `time_bar_after_going_back`, `inn_with_people` (Human 5 and 8), `mouse_over_news`, `crowd_with_peoples`.

## Files Changed
- `viewer/core/derived/{events,world_event,tally}.gd` (new), `fight.gd`, `fights.gd`; `viewer/core/{clock,record,source}.gd`.
- `viewer/map/{map_view,opened_places}.gd`; `viewer/test/core/events_test.gd` (new), `viewer/test/map/opened_test.gd`.
- `viewer/hud/hud_telling.gd` (new), `hud.gd`, `hud_lists.gd`, `list_rows.gd`, `thing_panel.gd`, `lists/{events,words}.json`; `viewer/test/hud/{telling_test,hud_lists_test}.gd`.
- `docs/viewer/{viewer_core,hud}.md`; this ticket's `test_plan.md` and `investigation.md`.
- Step 2: `viewer/core/{shared_state,source}.gd`, `core/derived/events.gd`; `viewer/hud/news_panel.{gd,tscn}`, `news_row.tscn` (new), `panel_source.gd`, `hud.gd`, `hud_telling.gd`, `thing_panel.{gd,tscn}`, `hud_theme.tres`, `hud_lists.gd`, `list_rows.gd`, `forms/{links,when}_form.gd`, `lists/{kinds,pages,facts,words}.json`.
- `viewer/{main.gd,start/run_parts.gd,map/map_view.gd,tools/save_picture.gd}`; tests `test/hud/news_test.gd`, `heard_for_tests.gd`, `test/map/event_open_test.gd` (new), `test/hud/hud_test.gd`, `test/core/{shared_state,events}_test.gd`.
- `docs/viewer/{viewer_core,hud,map}.md`.
- Step 3: `viewer/core/{source}.gd`, `core/derived/{fights,moments,creature_values}.gd`; `viewer/hud/{hud,hud_telling,time_bar,news_panel,number_panel,hud_lists,list_reader,list_rows}.gd`, `forms/hud_form.gd`, `forms/bar_form.tscn`, `news_row.tscn`, `hud_theme.tres`, `lists/{events,words,facts,pages,kinds}.json`.
- `viewer/{main.gd,map/edge_marks.gd}`, `tools/{save_picture,creature_texts}.gd`; tests `test/hud/{not_ahead,building}_test.gd` (new), `news_test.gd`, `telling_test.gd`, `thing_panel_test.gd`, `hud_test.gd`, `test/core/worked_out_test.gd`, `test/map/event_open_test.gd`.
- `docs/viewer/{viewer_core,hud,map}.md`.

## Completion Summary
The news tell what was watched happening, an event opens at its moment and place with who, whom and what led to it, and the way leads back. The time bar marks deaths and big events up to what was watched; buildings say who is inside; pointing at a fact explains it.

- Known gap: Names inside a sentence of the news are no links; they are in the opened event.
- Known gap: The part of the time bar not yet watched is drawn like the rest.
