---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE
date: 2026-12-29
tags: []
---

# investigation: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE

Trace of the hunted worker on the walking clock (throwaway run q1154): KEEP_AWAY held from tick 7, bid 50 each turn; at tick 18 the worker arrives, the wolf is 5 tiles behind, reads IN_VIEW, no proposal is made, curiosity takes over and the gap shrinks to 2 by tick 25.

- `_read_threat` gives CLOSING only through `closed_the_distance` with its default bound THREAT_RANGE (4), and NEAR only within that range too. Beyond it: IN_VIEW, which no proposal answers.
- A held FLEE is covered: `_fled_from` + `_flight_holds` call `closed_the_distance(..., within=math.inf)` and read the pursuer as ENGAGED. `_fled_from` leaves a held KEEP_AWAY out on purpose.
- `closed_the_distance` compares the other's present and previous position against the subject's present one, so only the other's own step counts, and only while recent (`closing_recent_ticks`).
- On main the fault is reachable too; it is rarer because steps follow the readiness bar.
