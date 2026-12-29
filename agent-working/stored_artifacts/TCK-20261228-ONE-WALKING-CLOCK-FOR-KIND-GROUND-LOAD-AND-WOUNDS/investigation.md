---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read, not run, at 038cf0a1cc (code equal to main 380d9b03a3). Find code by symbol.

## What decides a step today
- `MovementSystem._step_ready_tick`: base = the carried `step_ready_tick` if within the last tick, else now; plus `step_cost(entity, tile_cost)`. A step is taken on the first whole tick at or after it; the fraction carries and is always under one tick. So 1.25 works without a new field.
- `step_cost`: the ground's number; with a held state `max(ground, 1.0) x slowest pace`. One state exists: `injured`, 1.4.
- Ground: plain 1, road 0.5, forest, cave, ruin 1.5, swamp, river 3, mountain 4, snow 1.6, volcanic 1.4.
- A yes or no gate beside it, `verify_mover`: readiness at least `move_cost` / (weather x mode). `move_cost` = max(5, 10 + worn weight / 5 - agility x 0.1). It delays a step after a blow and never lengthens a tile.
- Stamina: 3 a step, no effect on pace.

## Copies and estimates
- `need_pull.TICKS_PER_TILE = 1.0`, read by the goal scorers, tactical rest and the work shift.
- Windows: `MOVING_WINDOW` 3 and `quarry_motion_window_ticks` 3. Wounded on swamp, a step is 4.2 ticks today already, so the gap exists on main; slow kinds make it common.
- The interception aims a fixed two tiles ahead; flight compares no speeds. Both belong to later tickets.

## Kind, size, load
- `speed` in the species rows: a band with no reader. Bodies get no attributes by kind yet.
- Size comes from the body model through `get_kind_properties`: medium human, wolf, elf, dwarf, lizardfolk, undead, spirit; small goblin, spider, slime, small plant eater; large orc, troll, dragonkin.
- Item weight by sort in `src/core/items.py`; no item row sets its own. Worn items are references into the bag, so the bag's weight holds them already. A guard: sword 3 and leather 8 = 11 of 50, a share of 0.22: not slowed.
- `calculate_total_weight` has no caller in src.

## Two bodies, one tile
- The movement phase routes bodies by ascending id and the first claims; the occupancy phase settles the rest by lowest id.
- No field says when a body started. The carried clock value and `wait_count` together say it (plan, decision 8). `wait_count` counts blocked ticks, falls to 0 on a step.
- A step refused by the occupancy phase keeps the step's time and stamp in its navigation update (read, to be shown by a test).

## Tests and rules that state today's law
`tests/unit/engine/`: test_terrain_cost_is_time, test_swaps_and_yields_pay_step_time, test_body_states, test_terrain_cost_from_content, test_need_pull. `tests/unit/movement/`: test_occupancy_conflicts, test_position_swap. `tests/mechanic_scenarios/`: test_a_badly_hurt_body_walks_slower_until_it_heals and the quarry and meal scenes beside it. `tests/unit/core/test_rpg_depth`. Tuning literal rows for `TICKS_PER_TILE` in both files under tests/architecture. Bible 02 section 8, 01 (two lines), 03 (inventory row), attribute contract (two lines). Divergences 2.124, 2.126, 2.128, 2.270.

## Not confirmed
- Whether tests beyond those above pin the lowest-id claim.
- How many existing scenes count the ticks of a walk by a body with a kind.
