---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE
phase: open
date: 2026-12-11
tags: []
---

# TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE

## Title
The search probe measures distance the way the sense gate does, a carcass shows food only when it holds food, and a lodged body marks no searched cells

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
An external static review of src/engine/known_places.py, done for PR #1098 and pasted by the owner, was relayed by lead-planner-u24 on 2026-12-11. rpg-planner triaged it by reading the code at 5e2b344e2 (inspected, not executed). All three defects below predate S2b-i (S1/S2a code), so none is fixed in #1098.
1. **Search probe distance (High, real).** _class_perceived (about l.188-196) passes distance = reach = search_cell_tiles + search_mark_tiles. The gate's scored channels use `distance` as the MANHATTAN falloff (gate.py docstring about l.194), while `reach` is Chebyshev (touch only). A cell's far corner at Chebyshev reach can be up to 2x reach in Manhattan terms, so the probe can say a class is perceivable at the far corner when perceive_places' real test (Manhattan dist, about l.160) would fail. The result: cells are marked swept with food in them unseen.
2. **Carcass food sign (Med, real).** carcass_sign (about l.106-110) sets food_visible for ANY stack > 0. Corpses hold non-food stacks too (corpse_goods.py: every non-coin, non-meat stack becomes a ground item), so a gear-only carcass advertises food. node_sign checks food.
3. **Lodger marks (Low-Med, plausible).** _known_places_write (about l.679) has no lodger early return. perceive_places, arrival_places, gone_places and arrival_refusals each return empty for a lodger, but the marks pass (marks_for with hunger_project_active and search_probe) still runs, so a lodged body on a hunger project may mark cells as swept. To verify with a test.
4. **Perf flag only** (owner 11-30, no engine optimisation): _candidates scans all buildings and corpses per perceiving body, O(E x (B + C)), while nodes use the spatial index. Recorded here; no change.
5. Fresh-eyes review of PR #1098 (owner #1093 7607385666; reviewer read the diff 0a82aafca..d3f4a96d, inspected, no runs). Low-severity items routed here; the medium and high ones are fixed in #1098:
   - (a) The marks pass in _known_places_write calls search_probe with no extra classes, while _search_step's earn SEARCH adds CLASS_BUILDING. A coin keeper whose diet has nothing searchable gets SEARCH opened but never writes proximity marks. Plausibly dead today; confirm whether any such kind exists.
   - (b) A refused_tick later than state.tick (a hand-built or loaded state) keeps the place locked past the window. Also, with_refusals and _nearest_known_building read the global perception_settings() instead of the settings passed in.
   - (c) _search_blocker can count a known workplace that could not pay a wage (the finder works by sign) as "a way to earn blocked only by a threat". Plausible.

## Scope
1. Probe: the distance passed is the worst-case Manhattan distance of a cell's far corner from the mark distance. Add a far-corner/diagonal test where Chebyshev passes and Manhattan fails.
2. Carcass sign: food_visible only if a stack is food (the same food check node_sign and the diet readers use). Test a gear-only carcass and a meat carcass.
3. Lodger: a test first. If it's real, add an early return in _known_places_write for lodged bodies, plus a test.
4. Fold in the reviewer's suggested tests that are still missing (list them in test_plan.md).
5. Proof: the three gate worlds, base vs head (hunger rows, the S2a rows, F2), with digest moves named. Items 1 and 2 change what bodies see and search, so expect digest moves.

## Out of Scope
The perf change (item 4). The starving-body search changes (TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT), which touch the same search code. Sequence the two so that one lands first and the other merges main.

## Acceptance Criteria
- The three fixes, each with a test that fails on the old code.
- Gate-world rows base vs head, with starvation deaths named. Bible 04, the parity rows and mechanisms.yaml (known_places) match.

## Related Tickets
- TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES (PR #1098, where the review came from)
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/engine/known_places.py, src/world/perception/gate.py, src/engine/corpse_goods.py, src/engine/search_cells.py

## Assumptions / Open Questions
- Item 1's fix may make more bodies' searches NONE_SEARCHABLE or TOO_DARK. That is a behaviour move to measure, not a reason to keep the optimistic probe.

## Durable state, lifecycle and clocks
None new.

## Problem
The search probe, the carcass sign and the lodger marks can claim a body sensed or swept what it could not.

## Approach
Small targeted fixes with failing-first tests, then the gate-world measure.

## Revert Path
Revert the slice PR.

## Implementation Notes
Planner rulings (rpg-planner, 2026-12-11): this slice lands FIRST, done by this seat on branch search-probe-matches-senses off main; the starving-body ticket waits and merges main after it. Runs: host slots from rpg-planner only. Plan: staging_artifacts/<id>/plan.md.

## Test Summary

## Files Changed

## Completion Summary
