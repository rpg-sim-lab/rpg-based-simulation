---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
phase: open
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE

## Title
Each kind has an activity period, and each body has a hazard tolerance

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1: "An activity period per kind, and hazard tolerance per body."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Declare the activity period per kind and the hazard tolerance per body in content.
2. Wire their readers.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- Both are declared in content and read by decisions, with no name branch.
- A test pins one kind active by night and one by day.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
content schemas, src/strategy/, hazard handling

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes

**Test inputs moved, assertions unchanged (old -> new):**
- `test_sleep_debt_collapse.py` window 700 -> 1200 ticks (a collapse now sleeps down to 5).
- `test_lodging_no_bed_and_arrival.py` (lodger rest end) debt 59.95 -> 6.15.
- `test_rest_in_place.py` (nearly rested sleeper) target the far inn -> no place.
- `test_a_blow_wakes_a_sleeper_through_the_real_kernel.py` the attack is staged as the striker's task.
- `test_personality_goal_modifiers.py::test_life_stage_multipliers` debt 50 -> 80 (the +30 night addition is gone).
- `test_expanded_goals.py` two town-return tests debt 90 -> 10 (a body with no bed now chooses to rest at 90).
- `test_sleep_ledger.py` rested wake debt 10 -> 4, plus a row pinning that 10 is not rested.
- `test_starving_search.py` night search against sleep (rpg-designer accepted the new order, 2026-12-13): the wolf rows 20 (searches) and 90 (sleeps) become human 20 searches, 90 searches, 96 sleeps and wolf 97 searches, compared after the modifier chain.

**Review fix, the walk-or-rest line (rpg-planner, 2026-12-13):** `tactical_rest` compared with `ESCALATION_FULL` (0.85), where sleep's escalation now starts, so a sleep that won on its escalation always lay down in the open. It now uses `sleep_numbers().pull_full`. Inputs moved in `test_rest_in_place.py`, assertions unchanged: far inn debt 75 -> 89, near inn 84 -> 97.6, the tactical pass 80 -> 90, per-kind rates 76 -> 91, never-tires 76 -> 91. Added: a tired body walks to a bed it reaches before the collapse line; a blow gets a sleeper below 98 up (real kernel).

**Re-recorded fixture (rpg-planner ruling, 2026-12-13, intended change):** `event_extractor_characterization/kernel_runs.jsonl`, 125 of 400 rows, all in `lifecycle_full_coverage_world:42`. Commit c96e28e78 switches `rhythm_strength` on for twelve kinds, so at world time 52 an orc with peak hour 15 is in deepest rest: guild and region_stabilization score at 0.2 and recover (1.0) wins. Orc 29 goes 'guild' -> 'recover' at call 51; first event change at call 75.

**Known limit:** a starving body in its active hours does not choose sleep, it collapses. On main it collapsed too, because the bedless sleep goal had no target (both by reading, not run).

**Assertions changed (rpg-planner ruling 2026-12-13):** `test_service_admission` [ATOMIC-False] expects `rest_here` at the body's own tile, was no target; `test_project_capacity` expects a fatigue project at `rest_here`, was `town_return` (test renamed); the registry pins 414 -> 418 and 277 -> 281. Then `unbound_files` 281 -> 278 (rpg-planner ruling 2026-12-13): the review fixes cite `core/activity.py`, `content/activity_settings.py` and `engine/interruption.py` in `registries/mechanisms.yaml`; they are true bindings, so the count goes down, which is what the pin tracks.

- `test_activity.py` call shape `time_factor(..., Rhythm(...), ...)` and its import.

**Staged blow, a gap in coverage:** in the first run of `test_a_blow_wakes_a_sleeper_through_the_real_kernel.py` the wolf beside the collapsed human never landed a blow, and why it chose no attack is unknown. The test now stages the attack as the striker's task, so it no longer covers that choice.

**Night search and the day/night factor do not both scale one score (checked at the merge of main f2c89cdaf, by reading):** `search_night_utility_factor` (0.75, `data/content/perception/perception_settings.yaml` line 73, applied in `src/ai/goals/scorers.py` `_hunger_without_open_way`) scales only the need's addition of a night search; the day/night factor turns down only the base score (`score - escalation`), and hunger's multipliers are `{active: 1.0, rest: 1.0}` (`data/content/strategy/activity_settings.yaml` line 26).
- 2026-11-21 (rpg-designer finding, via rpg-planner; inspected by rpg-planner-ubuntu at e72270894 and 87792e3e8): no code at either sha declares a kind's active period. SURV-08's periods exist only as owner text (Q5(a)). The O3 trace (TCK-20261121-MEAT-EATERS-IN-FRONTIER-LIVING-WORLD-ATTACK-PEOPLE-FORTY-TIMES-MORE-AFTER-THE-NIGHT-AND-SLOT-FIXES) measures rule R5 against a kit-side copy of that table. An R5 miss there is tagged "SURV-08 law MISSING in code" and is evidence for this ticket either way.
None yet.

## Test Summary

## Files Changed

## Completion Summary
