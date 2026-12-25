---
status: active
layer: testing
authority: P2
artifact_type: investigation
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT
date: 2026-12-25
tags: [testing]
---

# Investigation: TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT

Does the replay hold every change of a place, a region and a building? Read from the code first, then checked on the real kernel.

- A replay record holds the refined state update of one tick (`StateUpdate.replay_form`); record `t` leads from tick `t` to `t + 1`.
- Places change through `node_updates` (`charges_delta`, `cooldown_set`) and `nodes_add`; region danger through `hazard_level_set`; buildings through
  `hp_delta` and `functional_set`, with the apply path's clamp of health and "0 HP does not work".
- Region trauma and stability recover outside the record. This block reads neither.
- Check on main ce3f485c5, `crowded_frontier` seed 42: 0 of 1500 ticks differ between the carried values and the live state, and 0 of 400 ticks with
  forced start values (region trauma, emptied cooling places, closed buildings). Changes seen: charges, added places, cooldown, danger, open or
  closed. Building health changed in neither run; built data covers it.
- A first run showed 44 differing ticks: the check itself numbered the ticks one off.
- A value written as absolute (danger, cooldown) and missed once is overwritten by the next write and shows on one tick only.
