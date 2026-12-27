---
status: active
layer: simulation
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE
phase: done
date: 2026-12-27
tags: [cooperation, social]
---

# Investigation

Counts, from host run q647 (seed 44, ticks 0 to 270; the commits are in the investigation of TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED): 101 accepted agreements, only two pairs repeated; on main before #1365 there were 22, over 12 pairs. An earlier trace is in this ticket (2026-12-24): one pair completed 283 agreements in 1,000 ticks, ten open at once.

Cause: the check for an open offer counted offers only, so an accepted one no longer blocked the next.

The three-world count at t500, t1000 and t2000 was not made. rpg-planner ruled on the counts above.
