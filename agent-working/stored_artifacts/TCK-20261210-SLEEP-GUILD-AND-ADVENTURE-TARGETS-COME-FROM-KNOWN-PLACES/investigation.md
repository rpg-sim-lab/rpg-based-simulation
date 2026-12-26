---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
artifact_type: investigation
tags: []
date: 2026-12-26
phase: open
---

# Investigation: PR A (beds and gone places)

Written at close (2026-12-26), from the reads recorded in `plan.md` before and during the work. Source read only.

- Sleep and recover picked `nearest_building("inn")` on the true map; the adventure recover route did the same (plan, "Rows").
- A recover project reaching an inn got a bare idle update: `building_arrival_update` handled hunger and fatigue only (plan, "Re-checked against 19770e06f"). rpg-planner then ruled that a recover arrival gets the bed verdict.
- Nothing on arrival released a body whose target building was gone (plan, "A place that is gone").
- `bed_reach` was a source constant read only by the sleep and recover way check.
- Old saves: a slotted record unpickles by position, so the renamed field needs a schema rename declaration and a value upgrade.
