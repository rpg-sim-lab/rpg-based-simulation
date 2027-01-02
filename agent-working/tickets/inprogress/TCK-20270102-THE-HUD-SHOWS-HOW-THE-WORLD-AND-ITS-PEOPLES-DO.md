---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO
phase: in_progress
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO

## Title
The HUD shows how the world and its peoples do

## Status
IN_PROGRESS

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

## Test Summary
Step 1: `viewer/test/core/peoples_test.gd` (10 tests: small records, and a nightly record against a count made from its rows at ticks 1000, 3000 and 7200). All Godot tests: 270, no failure.

## Files Changed
Step 1: `viewer/core/derived/peoples_values.gd` and `number_line.gd` (new), `viewer/core/derived/tally.gd`, `viewer/core/source.gd`, `viewer/core/fact_value.gd`, `viewer/test/core/peoples_test.gd` (new), `docs/viewer/viewer_core.md`.

## Completion Summary
