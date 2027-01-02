---
ticket_id: TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-03
tags: [hud]
---

# Investigation: how the world and its peoples do
- Already there: number alive in all and per people by tick with its change in a day (`Tally`, `Source`), events with killer, cause and people gone (`Events`), the peoples switch with key P, colour and dot per people (`PeoplesLooks`), the lines of an opened people's members on the map, and the building's list of who is inside (scope 4 and 5 of the ticket).
- Missing: the peoples as a list, births and deaths per people, causes, who kills whom, members in order; the forms list of rows, comparison bars and line over time; the pages; the switch in the HUD.
- The world's own record names 17 peoples, also some that never had a member. The nightly record has 41 deaths: 25 in a fight, 16 by a hazard.
- The list of news draws only the rows one can see, but knows events. Its row keeping is what the new list needs as well.
- Proven ways (`docs/viewer/proven_ways.md`): `ProgressBar` and `draw_polyline` of Godot; a list that draws only what is seen, as in `ItemList` and `Tree`. The small line has no axes, so no chart add-on is needed.
