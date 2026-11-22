---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX
phase: open
date: 2026-11-22
tags: []
---

# TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX

## Title
Trace why two wolves starve on the prey strike-back fix (#992) but not on main: hunts refused, or a fallback that never takes over

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P1

## Request Summary
testing-planner's gate read of #992 (head dffe0a6e14e98369d272135108ead954a5e0a536; #715 7079655858) shows 2 NEW V3 rows that main 67c65321 does not have:
- frontier_living_world s42: wolf 47 starves at t3553;
- frontier_living_world s45: wolf 49 starves at t3969.
In both, HUNT_EAT_RAW and SCAVENGE are untried.

rpg-designer (via lead-planner-u24 and lead-planner, #715 7080174874) asks for a read-only side-by-side trace to choose between two readings:
- (a) EXPOSED: prey now lawfully strike back, so hunts fail, and the fallback does not take over;
- (b) REGRESSION: #992 removed `attack_allowed`'s target-task clause, so attacks main allowed are now refused (FRIENDLY_FIRE_ILLEGAL).

Owner dispatch GO: #715 7080441579, recorded word for word in the stored artifact below.

## Scope
- Build on a new branch off 67c65321, touching tools/rpg_measure/** and tests/tools/** only.
- Reuse the approved subject_trace kit (subject_trace_run.py, subject_trace_spy.py, subject_trace_launch.sh), with these changes:
  1. A `plan` subcommand: hand-written subjects (`--subject seed:id:lo:hi`) written as subjects.json in the existing schema, with the plan's sha256 pinned in the record set.
     - s42 wolf 47, window 2953-3653;
     - s45 wolf 49, window 3369-4069.
     Counterparts (any entity in a legality call with the subject inside its window) are recorded as rows of the subject, never as new subjects.
  2. Spy reads added per subject tick, all read-only calls of existing pure functions:
     - hunger and the other biological need fields;
     - `ways_in_reach` and `open_food_step_kinds` (src/ai/goals/ways.py);
     - hits taken (source id and hp delta from the typed hit record);
     - carcasses within the subject's way range (id, tile, distance).
     The legality wrap stays as it is (target, legal, reason, failure_text for every in-window call).
  3. Arms: NEW = dffe0a6e1, BASE = 67c65321, on fresh git-archive trees verified against ls-tree.
     - 2 seeds x 2 arms x (plain, then spy) = 8 processes at 4100 ticks;
     - the spy hash must equal the same run's plain twin.
  4. VOID rules: the existing ones (twin unequal, spy exception = exit 8, 0 rows in a window, offset drift, plan sha mismatch), plus VOID if NEW s42 wolf 47 does not die of starvation at t3553, or NEW s45 wolf 49 at t3969. BASE alive is expected context.
  5. Summary, side by side per wolf and arm, with no verdict line:
     - attempts per target with the legality reason counts, and the FRIENDLY_FIRE_ILLEGAL rows on NEW that BASE does not have at the same (target, tick);
     - hunger and hp curves; hits taken by source;
     - open ways and steps as runs; carcasses in reach;
     - per wolf, its last HUNT target and why the hunt ended (prey dead, prey out of range or fled, prey struck back, hunt refused), if the rows allow it (lead-planner's addition).
  6. Folded in from TCK-20261122-TRACE-KIT-CALENDAR-LOAD-WRITES-BYTECODE-INTO-A-FROZEN-TREE (closed by this kit's PR):
     - frozen-tree loads are immune to bytecode writing;
     - the heavy check also refuses on any other process pinned to cpus 4-5, including perf's obs_cost_arm;
     - the END wall= log line uses the process's own time;
     - the MotiveReads docstring is fixed.
- New controls:
  - plan-schema round trip;
  - each new field on a 300t fixture;
  - the summary surfaces a planted NEW-only FRIENDLY_FIRE_ILLEGAL row (one firing case, one non-firing case);
  - the hunt-end classifier;
  - the bytecode control (fails on the old loader);
  - the heavy-check control (catches an obs_cost_arm-shaped process pinned to cpus 4-5, and never matches its own shell).

## Out of Scope
- Any change to src/, or to #992 itself. Which reading holds is rpg-designer's ruling.
- Gate known entries or a cause ticket: filed by their owners after the ruling.
- Sealed run dirs from earlier traces: never edited.

## Acceptance Criteria
1. The kit shas and controls are verified by rpg-planner-ubuntu, S2'd via lead-planner, and approved by rpg-designer before any run.
2. The smoke (300t, NEW s42 plain + spy) and the full run each go under their own lead GO with a record set.
3. The full run is sealed (SHA256SUMS), with no VOID reason, and both NEW deaths are reproduced.
4. The summary gives every item in Scope 5 for both wolves on both arms.
5. The raw rows and summary reach rpg-designer via lead-planner.

## Related Tickets
- TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS (#992)
- TCK-20261122-TRACE-KIT-CALENDAR-LOAD-WRITES-BYTECODE-INTO-A-FROZEN-TREE
- TCK-20261121-MEAT-EATERS-IN-FRONTIER-LIVING-WORLD-ATTACK-PEOPLE-FORTY-TIMES-MORE-AFTER-THE-NIGHT-AND-SLOT-FIXES

## Related Docs
- tools/rpg_measure/person_attack_kit_note.md
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX/owner_dispatch_go_2026-11-22.md

## Related Code Areas
- tools/rpg_measure/subject_trace_run.py, subject_trace_spy.py, subject_trace_launch.sh, person_attack_summary.py
- src/engine/hostility.py (attack_allowed; read only)
- src/ai/goals/ways.py (read only)

## Assumptions / Open Questions
- rpg-planner-ubuntu's expectation, not verified: reading (b) can bite only on attacks where neither side appraises the other as PREDATION and no recent hit exists (for example a wolf's defensive swing at a non-prey attacker), not on plain hunts. The data decides.
- "Closed reasons" for a way go only as far as the code exposes them. For a closed step, the kit records the step's inputs, not a reason string.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
