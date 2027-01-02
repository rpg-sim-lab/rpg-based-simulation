---
ticket_id: TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Investigation: the HUD shows one creature from lists
- Design: docs/viewer/hud_design.md (approved, rpg-private#2 8303506388). Core: docs/viewer/viewer_core.md. `Source.value(thing, name, tick)` already gives a value with its status; `SharedState` already holds the opened things, back list and filters.
- Raw fields are not enough for a panel that holds no formulas. Missing as named values of the core: a body's display name, the kind of its goal and whom it is about (`goal` is an object: objective_kind, project_kind, target_body), its people as a thing that can be opened, the parts of a death (cause, killer, moment), and who is alive now.
- Recorded per body today: position, target, movement_mode, lodged_in, gold, hp, max_hp, alive, level, faction_id, work_kind, goal, out_of_breath, wounds (since #1566). Needs, action, readiness, gear, stats, stamina: not yet.
- A click on a body comes with the next map ticket. Until then a creature is opened from a page "who is alive" of the world, behind the number alive. This is list rows, no extra form: the people's page needs the same one later.
- The form "line over time" is first needed by the world view. By the design's own rule (section 5, F5: a form is built when a page first needs it) it moves to TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO.
- At 16x the picture changes up to 80 times a second with 55 bodies and more. Some worked-out values walk the whole record (`heading`, deaths); asking for them on each change is too dear. Panels update at most once a frame and only values they show.
- No picture for HUD facts exists yet: a word stands in (hud_picture_list.md).
