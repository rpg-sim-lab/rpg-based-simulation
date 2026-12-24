---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN
phase: inprogress
date: 2026-12-24
tags: []
---

# Test plan

- Time to death at levels 1.0 to 4.0, max_hp 60 and 900, awake and resting, within 5% of the ruling's formula; an enduring faction loses nothing; D > 0 at load.
- SPC-S16 through the real kernel: the worker who stays in `deep_forest` dies of HAZARD at the computed time; a there-and-back visit costs health and kills nobody; the near-forest arm is unchanged.
- Calamity and MIASMA scaling as totals over a window.
- Losses that share a tick (hunger alone, land, a survived hit, both, with full sleep debt): dead at 0 HP on that tick, one death record, cause STARVATION; the land that takes the last point itself stays HAZARD. Red on the old code first.
- One real-kernel scenario with a control on main: frontier_living_world, seed 42, 2400 ticks, default flags; deaths by cause and by last task, bodies at 0 HP alive counted on every tick.
- Tests that pinned the old formula are restated: weather, regional consequences, passive consequences, recovery gaps, the two death-attribution files.
