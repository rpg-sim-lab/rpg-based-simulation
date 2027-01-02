---
ticket_id: TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-03
tags: [hud]
---

# Investigation: what happened in a run
- Nightly record (frontier_living_world, seed 43, 7201 ticks): 172 blows are 141 fights by the rule of `Fights`, 41 deaths (25 by a fight with a named killer, 16 undead corruption without one), 14 arrivals (13 births and one goblin that rose as undead), 25 level changes. So about 200 rows; a bigger world has thousands.
- Level changes stand only in body rows, not in marks: finding them means reading every row, about 0.9 s here and about 50 s for a 200 MB record. Opening parses every row once to check it (`RecordFeed._take`), so the tally belongs there.
- The same tally serves the number alive of a day before (today it reads up to 99 rows and doubles a long jump) and the lines over time of the next ticket.
- There: `Fights`, `Deaths`, `DeathIndex`, `Moments` (texts of the web page; the HUD's texts come from lists instead), `SharedState` with back list and `go_to`, `Hud._open`, forms with links, `places.json` with a row `news`, `events.json` empty.
- `SharedState._leave` notes nothing when no thing is open: an event opened from the news would lose the tick. `OpenedPlaces` uses a stand-in id for events (Vector3i) from the ticket before; it is replaced by the event's own place.
- A death mark has cause, hazard, killer, no fight: the death belongs to the fight of the same pair that is not yet over by the rule of `Fights`.
- Known from other games: a log with few weights and a click that goes there (RimWorld letters and history, Dwarf Fortress announcements); rows made only when seen ([LazyListBox](https://forum.godotengine.org/t/high-performance-listbox-lazylistbox/122056)).
