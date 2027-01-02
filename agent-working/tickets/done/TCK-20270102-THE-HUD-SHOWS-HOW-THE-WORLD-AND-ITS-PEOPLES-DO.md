---
status: historical
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO
phase: done
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO

## Title
The HUD shows how the world and its peoples do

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
files 8; src 0; layers 1

## Request Summary
The fourth question of a watcher: who grows, who dies out, what kills most.

## Scope
1. World view with the pages Peoples and Deaths.
2. One people: number and its line, born and died in the last day, who died lately, what killed them, who is alive, strongest first.
3. The switch `which peoples live where` on the page Peoples; its list is the legend. The core keeps the switch; colour and dot shape per people come from one table shared with the map.
4. An opened people gives the map its members.
5. A building: its kind and who is inside.
6. The forms these pages need: list of rows, comparison bars, line over time.

## Out of Scope
The page Places, trades, quests.

## Acceptance Criteria
- Proof 5 of section 6 is a test.
- No panel or form holds the name of a fact, event or kind, a colour or a size; a check finds none (section 5, F4 to F6).
- On a nightly record the numbers per people equal a count made straight from the record, at three ticks.
- A list of 500 bodies draws only the rows one can see.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK (before this one)
- TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK (peoples switch and member marks on the map)

## Related Docs
- docs/viewer/hud_design.md (section numbers below are its)
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
none yet

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Numbers alive (in all and per people) over time come from the counts made at opening by TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK. They must not read the rows again: they are counted once, where every row is parsed anyway, and the number of a day before is taken from there. On a made-up 200 MB record that question alone reads up to 99 rows of 3 to 4 ms and doubles the longest jump (0.5 s). The rules for gaps and damaged rows stay the same.
none

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
Single creatures say nothing about which people is dying out.

## Approach
Counts and changes per day are named values of the core, worked out once per tick that is shown.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes
Step 1 of 2, the core (`docs/viewer/viewer_core.md` has the names): `PeoplesValues` works out the peoples, the day of one people, causes, who kills whom, members and the number's course, asked through `Source.value`. The tally also notes the people of each body by tick. A value counted over a day carries `since` when the record is shorter than a day.

Read as ruled or chosen: "most lost" is the number of deaths within the day; the causes of one people are of the deaths of the day, those of the world of all deaths up to the tick.

Step 2 of 2, on screen (`docs/viewer/hud.md`): the pages Peoples, Deaths and one people; forms for rows, comparison bars, a line and a switch; the sign beside the number alive while the map tells the peoples apart. The HUD looks its places up by path now: a people's row has parts named as the screen's, and the time bar was moved into a row.

Finishing, after the pictures: the words "In the last day" stand once on a line across a people's page; a long list at the end of a page takes the height left, so one scroll bar stands where four rows fit; comparison and people bars have a calm colour of their own; a comparison stops at ten entries and says how many more. The large graph's floor line is transparent in the theme, so that one line parts the page.

Two repairs: the switch has its own track and knob in the theme for both states; in a narrow window an opened thing takes three quarters of the left column (`narrow_share` in `places.json`) and a long list at the end of its page asks for two rows at least, so that only that list scrolls.

## Test Summary
Step 1: `viewer/test/core/peoples_test.gd` (10 tests: small records, and a nightly record against a count made from its rows at ticks 1000, 3000 and 7200). All Godot tests: 270, no failure.

Step 2: `viewer/test/hud/forms_test.gd` and `world_pages_test.gd` (new). Proof 5 and the list of 500 names: `viewer/test/hud/thing_panel_test.gd`; 500 rows: `forms_test.gd`; member lines: `viewer/test/map/opened_test.gd`; names, colours and sizes: `viewer/test/hud/hud_code_test.gd`. All Godot tests: 280, no failure. Pictures of a nightly record looked at (`viewer/reports/world`). No speed measurement.

Finishing: new tests for the ten entries and for the growing list at three window heights; the building and people page tests follow the new forms. All Godot tests, `test/art` on release rc-0014 too: 282, no failure. Pictures looked at again: a people at 3000 and at the last tick, Deaths, Peoples at 900x700 and 1280x900.

Two repairs: two tests in `viewer/test/hud/world_pages_test.gd` (the switch seen in both states; the narrow column). All Godot tests: 284, no failure. Pictures looked at: `viewer/reports/world/switch_off.png`, `switch_on.png`, `narrow.png`.

## Files Changed
Step 1: `viewer/core/derived/peoples_values.gd` and `number_line.gd` (new), `viewer/core/derived/tally.gd`, `viewer/core/source.gd`, `viewer/core/fact_value.gd`, `viewer/test/core/peoples_test.gd` (new), `docs/viewer/viewer_core.md`.

Step 2: `viewer/core/` (`tally.gd`, `source.gd`, `peoples_values.gd`), `viewer/hud/` (forms, lists, theme, panels, `seen_rows.gd` new), `viewer/test/`, `viewer/tools/save_picture.gd`, `docs/viewer/{viewer_core,hud,map}.md`.

Finishing: `viewer/hud/` (forms `names_form.tscn`, `name_row.tscn`, `part_form.*` new; `rows_form.*`, `compare_form.*`, `hud_form.gd`, `hud_forms.gd`, theme, lists, `thing_panel.*`, `hud.gd`, `hud_words.gd`), `viewer/test/hud/`, `docs/viewer/hud.md`.

Two repairs: `viewer/hud/` (theme, `hud.gd`, `news_panel.gd`, `thing_panel.gd`, `forms/hud_form.gd`, `forms/rows_form.gd`, `hud_lists.gd`, `list_rows.gd`, `lists/places.json`), `viewer/test/hud/`, `docs/viewer/hud.md`.

## Completion Summary
The world's pages tell which peoples lose and grow, what kills and who kills whom; a people's page tells its number over time, who was born, joined and died, and who is alive. The switch for the map's colours stands beside its legend.

- Known gap: The page Places is not part of this (rpg side facts are missing).
