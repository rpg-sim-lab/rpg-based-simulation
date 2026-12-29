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

**ON HOLD, see the ticket. Do not build this version.**

One step, on top of the walking clock. Version 2, after the design check (FIT_WITH_NOTES, 2026-12-29; all its points are taken in).

1. **Data.** `swing_ticks: 4` in one row with the other common numbers of a blow; the graze change moves the bar's numbers beside it. An optional `swing_ticks` on a skill's row. Checked at load: 0 or more, and shorter than the time between two blows of the QUICKEST body, computed by the function that gives the bar's gain, not the common 11 ticks: else a quick body would stand as long as it keeps striking.
2. **One new field, `feet_held_until`, on navigation.** The walking clock stays what it is, the end of the last step. A neutral name: a blow sets it today, anything that holds a body's feet may later. One helper, `feet_free_from(navigation)`, gives the larger of the two, and every gate asks it. Reason: with one shared number a swing cannot be told from a long step, and a refused step would wipe a swing out of the same update. The field needs its typed update (set, no-op check, merge that keeps the larger), its patch (the larger), the canonical form (present only once set, like the clock, so no new hash version), the list of fields a move copies, a checkpoint rule, and its line in the state document.
3. **The two blow sites** (plain blow and shot; skill) call one helper that writes the swing. Never tied to "100 off the bar": eating, gear, repair and harvest take it too. A refused blow returns earlier and has no swing; a dodged one has. The present instant blow around a body has none until area skills get their cast time on the action record; say so in the Bible.
4. **The same tick.** Blows come before walking. Three gates read the body as it was at the start of the tick and must also see this tick's update: the body's own step, the push-aside of a standing body (its update is not passed in today: pass it as the ids of the dead are passed), the swap of two bodies. The start of a step and the order for a wanted tile ask the helper too.
5. **Not a walker.** "This body walks" keeps reading the walking clock alone, so a swing is no motion to the ears or to a pursuer.
6. **Later plans.** The action record's start asks `feet_free_from`, this tick's update included; a body that struck this tick, or still swings, flees when its swing is over. The graze change divides the swing by its quickness; fractions work, the clock is a float.

No event: a blow is recorded already. SimQ sees the blows, not the standing.
