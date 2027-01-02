---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION

## Title
The review record of a run shows hunger, sleep debt and the action each body is in the middle of

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
From rpg-designer. A viewer that plays back finished runs starts after the milestone "creatures look after themselves" (rpg-private#2 8299664388) and reads the review record. The record holds no need and no running action: the first key frame of frontier_living_world, seed 42, in run 53211483095 names alive, faction, goal, gold, health, level, lodging, movement mode, breath, position, target and kind of work. With them a crowd at a door or a meal cut short can be seen in our own daily reading too.

## Scope
1. Each body's hunger and sleep debt, each in coarse steps (the step is a value of the recorder), written only when the step changes.
2. The running action: its row, what of it (the skill or normal attack row, the item), start, planned end and target, written when it begins, changes or ends.
3. The occupation also stands beside the faction, where it is written when it changes. Today it is written only when a body is first seen, so a body that changed its role keeps showing the old one (found by the viewer's seats; read in the code, not seen in a run).
4. The readiness bar (the live map shows it: rpg-private#2 8302590604): its value and its gain in a tick, written only when the bar leaves the straight line that the last written pair predicts (a blow, a stop while another action runs, hunger or lost sleep slowing it). A full bar stays full without a row.
5. The reader of the record passes the new fields on; older records without them still load.
6. The contract document of the record names the fields.
7. One shared way (rpg-private#2 8303224790): a fact of a body is one entry of one list (its name, how it is read from the body, how coarse it is), and the writer does "only when it changed" once for all of them. A second ticket adds gear, fight values, attributes, skills, wounds and stamina as entries only.

## Out of Scope
Stamina and the other facts of the second ticket. The viewer. New events, scores or weights. Swings as pictures.

## Acceptance Criteria
- Real kernel, default flags, two kinds of body: the record shows a need rising step by step and falling after a meal, and an action from its first to its last tick; a body given another occupation shows the new one from that tick on. Control: an action that is broken off ends in the record at that tick.
- The bar read back from the record equals the body's own bar at every tick of the scene, also across a blow and a slowed stretch.
- The state hashes of a run are equal with the recorder on and off.
- A tick on which nothing of this changes adds nothing to the file; the growth of the file for one daily cell is measured and written in the PR, the bar's share apart. If the bar alone makes the file much larger, its gain is written in coarse steps.

## Related Tickets
- TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (rides with it)
- TCK-20270102-THE-HARVEST-AND-CRAFT-EVENTS-SAY-WHAT-AND-HOW-MANY

## Related Docs
- docs/viewer/viewer_wiring_plan.md (section 5, row D)
- docs/observability/review_record.md

## Related Stored Artifacts
None.

## Related Code Areas
The review record, its rows and its reader in observability.

## Assumptions / Open Questions
- Rides with the delivery in which eating takes time, as a commit of its own; wanted before the milestone ends.

## Durable state, lifecycle and clocks
N/A: a recorder that only reads; nothing new is saved in the world.

## Implementation Notes
One list, `review_record_rows.BODY_FIELDS`. The bar's gain is the difference of the two states: the import contract keeps observability out of the engine module
that works it out. The header carries `full_readiness`. Open: the file's growth is not measured (script in the stored artifacts).

## Test Summary
Scene `test_the_record_shows_needs_and_the_running_action`, the record's unit and real-kernel tests; see the queued job named in the worker's report.

## Files Changed
`src/observability/review_record*.py`, `config/simulation_quality/review_record.yaml`, `docs/observability/review_record.md`, their tests.

## Completion Summary
