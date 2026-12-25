---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN
artifact_type: investigation
phase: done
date: 2026-12-25
tags: []
---

# Investigation

- `WorldCompiler.compile()` sets `town_center` only from a region of type "town"; highland_traverse's hometown was "settlement" (module `settled_quarter`, used by that world only), so it kept (0, 0).
- Probes, seed 42, 2400 ticks: main 5 of 13 people alive (6 HAZARD, 2 combat); only `town_center` moved, 13 of 13; the fix itself, 13 of 13.
- Check over the repository: every CITY place in modules, worlds and fixtures is in a "town" region (22 of 22 with the fix). Town services without a town: also `wilderness_survival`, a camp's healer hut, left as it is.
- Second finding: REGION_STABILIZATION targets the centre of the hazard region (TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING).
