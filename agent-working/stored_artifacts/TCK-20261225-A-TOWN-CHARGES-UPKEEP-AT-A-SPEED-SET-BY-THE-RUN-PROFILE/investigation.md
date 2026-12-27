---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE
date: 2026-12-25
tags: [determinism]
---

# Investigation (read at main dca88986a)

- `TownResolutionSystem.resolve` does the town heal, the suppression penalty, debts (oldest first), the shift-count reset and the treasury top-ups.
- Upkeep runs when `tick % (cadence.town_resolution * 2) == 0`; the kernel passes the profile's cadence.
- The same test also picks the heal's candidates: on such a tick every body is read, on other town passes only the dirty ones. So the heal depends on it and must keep it.
- The phase runs only when the town pass cadence fires, so an upkeep tick off the cadence would be missed.
- World settings of this shape exist: a one-record content family (hazard settings) with no code default.
