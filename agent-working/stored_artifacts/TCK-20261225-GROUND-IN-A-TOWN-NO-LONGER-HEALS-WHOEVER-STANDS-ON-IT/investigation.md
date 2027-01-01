---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT
date: 2027-01-01
tags: [determinism]
---

# Investigation (read on main 65e604d7e)

- The heal is `_town_heal_update` in `src/engine/town_resolution.py`, called from the entity loop of `TownResolutionSystem.resolve`. Nothing else in `src/` uses `PASSIVE_HEAL_AMT` or `_hunger_when_applied`.
- The rest of `resolve` counts `PRODUCTION_ROLE_VACATED` events by region. Upkeep has its own system (`src/engine/town_upkeep.py`).
- `get_relevant_entity_ids(state, update, "town")` has no other caller. The town set of `src/core/dirty.py` stays: the phase graph and the other town phases read it.
- `hunger_after_accrual` is also used by the apply path and stays.
- How fast it heals today: the table in the ticket, taken on 1937b1fd5. The new control row replaces it.
