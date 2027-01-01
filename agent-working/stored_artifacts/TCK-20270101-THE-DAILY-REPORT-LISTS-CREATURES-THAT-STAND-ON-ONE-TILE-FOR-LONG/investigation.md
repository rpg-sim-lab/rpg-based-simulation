---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG
artifact_type: investigation
date: 2027-01-01
tags: [testing]
---

# Investigation

Read from the stored review records of batch 53050047176 (24 runs of 7,200 ticks) with one-off scripts; nothing was run.

- Every stand over 1,000 ticks: 266. Most hold no goal (161 of them, by the goal held longest) or a rest goal, which is not what the ticket looks for.
- With the rule of the ticket: 30. In all of them the body stands on the target of its own goal and the goal does not end.
- town_return, human, 12: all on the town's centre tile, goal reached and not ended. Known: TCK-20261120-A-TOWN-RETURN-PROJECT-NEVER-COMPLETES-WHEN-ITS-TARGET-IS-REACHED.
- hunger, orc, 8: each waits about 1,209 ticks from about tick 1,800 or 4,200 of the run. That is the night (`src/core/calendar.py`), when a search pauses by design. Not a fault.
- hunger, small plant eater and goblin, 10: on or beside a food plant, some of it by day. Whether they eat or wait for it to grow is not in the record.
- The same rule on trial batch 53094063520 also gives 30.

Shape chosen from this: rows by goal and kind, not single bodies, because one cause gives many stands; and a night column, because eight of thirty are the night pause.
