---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING
date: 2026-12-29
tags: []
---

# Plan: the swing of a blow

One step, on top of the walking clock.

1. **Data.** `swing_ticks: 4` beside the readiness bar's own settings (with them once they are in data, else in the combat settings row); an optional `swing_ticks` on a skill's row, checked at load: 0 or more, and shorter than the time the bar needs to fill at the common pace.
2. **The blow.** Where a striker's update takes the 100 from its bar, it also names the tick its feet are free: tick of the blow + swing. One place, for a plain blow, a shot and a skill. A blow that is refused, and one that misses or is dodged: refused = no swing, dodged = swing.
3. **The later one counts.** Merging two navigation updates and applying one onto the stored value takes the larger next-step tick; today the last writer wins. A blow during a longer step must not free the body earlier. A step never sets an earlier tick than the stored one because it cannot start before it.
4. **The same tick.** A blow is resolved before the walking of the same tick reads the stored clock: read the value the tick's update already carries, so a body does not strike and step in one tick. Verify with the scene.
5. **Not a walker.** "This body walks" reads the clock because a long step looks like standing. A swing is not a step: the reader must tell the two apart from what is stored (the clock lies past the last step's own end). If that needs a new field, stop and report.
6. **Who else reads the clock:** the push-aside and the position swap refuse a body whose clock runs: right for a swinging body too. The order for a wanted tile: a body in its swing starts later, right.
7. **Rounding.** A body steps on the first whole tick at or after the clock, and the part of a tick is kept for the next step; nothing to change for 3.4 later.

No event: a blow is recorded already. SimQ sees the blows, not the standing.
