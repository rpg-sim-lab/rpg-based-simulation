---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE
date: 2026-12-29
tags: []
---

# plan: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE

One rule in `read_danger` (src/engine/decision/danger_reading.py), nothing else in src.

1. Generalise `_fled_from` into one read of the bodies a held FLEE or a held KEEP_AWAY names (for example `_held_against(entity, action)`), used twice. Keep `_flight_holds` unchanged.
2. In the loop of `read_danger`: a body named by a held KEEP_AWAY whose threat reads IN_VIEW and for which `closed_the_distance(other, entity, state.tick, within=math.inf)` holds is taken with standing NEAR. This also goes for one no longer in `listed` (as with the flight). A higher standing is never lowered. Keep `read_danger` short: put the rule in its own small function with a docstring.
3. Correct the docstrings that say "never a held KEEP_AWAY" and "`within` is for the flight hold alone".
4. Docs: Bible chapter 04 where the held flight is described (one or two sentences, no path or line number), divergence 2.344 at the end of the list in the form of 2.341.
5. No new event: say in the ticket that SimQ cannot see it.

Scope guard: no change to bids, settings, the flight, tactical or the goal scorers. If the scene shows that a held KEEP_AWAY is gone at the moment it is needed (cleared when the leg ends), stop and report `blocked` with what you saw; do not add a field.

No design-fit review: one existing rule gets a second reader; no record, no field, no mechanism.
