---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM
phase: done
date: 2026-11-22
tags: []
---

# TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM

## Title
Three bodies starve to death with ways untried (V3) once #991 stops the illegal town heal: the cause is unread

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Exposed by PR #991 (TCK-20261122-TOWN-TILE-HEALING-IGNORES-STARVATION-SO-A-STARVING-BODY-IN-TOWN-NEVER-DIES).
- The gate diff (testing-planner, #715 7076501395, plus the newest lead-planner comment): PR head 4e6a06fa5 (run 44998631861) against main 613a8365b (run 44998634291).
- 109 rows moved, consistent with starving bodies in town now dying.
- The gate is RED with three NEW unowned V3 rows, starvation deaths with ways untried:

| world | seed | entity | kind | tick | untried |
|---|---|---|---|---|---|
| frontier_living_world | 45 | 5 | human | 3472 | BUY, FORAGE, HUNT_EAT_RAW, INN_MEAL, WORK_SHIFT |
| crowded_frontier | 45 | 30 | goblin | 3618 | as recorded by the gate |
| frontier_living_world | 42 | 30 | goblin | 2588 | FORAGE, INN_MEAL |

rpg-designer ruled them EXPOSED, pre-existing defects, not a #991 regression. #991 only removes a heal past the line the law forbids (D36/D42), and these bodies were stuck before 95 and kept alive until now.

CAUSE UNREAD: the gate documents carry only id, kind, tick and the untried list. They hold no project, objective, step or wage fields, so no attribution can be made (ubuntu lead, 2026-11-22).

Two candidate causes, named and NOT claimed:
1. #781's earn_then_buy never-exit step: the step stays open and never pays, so the next step is blocked (trace kit v4 stage 2 is running and will show the mechanism).
2. Step A's resolved objective that keeps pulling (TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT). FLW/42 goblin 30 is the SAME body as the O3 stage-2 subject. Under #991 it starves at t2588, 22 ticks before the hunt killed it at t2610 on main's arm. rpg-designer's stage-2 read shows it held a RESOLVED fatigue objective for most of its window, so its not-eating may share Step A's cause.

## Scope
1. When #781's v4 stage-2 read is in: decide per row whether the mechanism matches earn_then_buy (then merge into #781's earn fix), Step A (then merge into Step A), or neither (then a read-only trace of these rows with its own S9).
2. Once the cause fixes land: re-run the gate. The three rows must be gone, or re-attributed with a cause.

## Out of Scope
- Any change to #991's heal gate. It is correct and is not to be changed to hide these rows.
- Any fourth V3 row in a later run. It is not covered here and needs its own read.

## Acceptance Criteria
1. Each of the three rows has a read cause (inspected/executed), linked to the ticket whose fix removes it.
2. The gate re-run after those fixes shows the rows gone or re-attributed.
3. The known entry for these rows is removed when they are.

## Known entry (for the owner packet on #991; testing-planner scopes it)

**Removed 2026-11-30** from tools/test_architecture/rpg_gate_known.yaml, together with this ticket's close (the three rows are absent on a6500f95e). A returning row reads UNOWNED and the gate goes red.
- It names exactly the three rows above (world, seed, id, tick, kind, untried list) and cites this ticket.
- It expires on the EARLIER of: this ticket's cause fixes landing (when the gate re-runs), or 2026-12-15.
- Not covered: any other row.
- Also in the same packet: RETIRE the #989 e55 entry (FLW s42 e55) with the reason "superseded: under #991 e55 no longer dies at this tick; the defect stays open under its ticket and shows as its own row if it recurs". The e55 ticket (TCK-20261121-A-SMALL-PLANT-EATER-STARVES-IN-FRONTIER-LIVING-WORLD-WITHOUT-TRYING-TO-FORAGE) stays OPEN.

## Related Tickets
- TCK-20261122-TOWN-TILE-HEALING-IGNORES-STARVATION-SO-A-STARVING-BODY-IN-TOWN-NEVER-DIES (#991, the exposer)
- TCK-20261023-FREE-MEAL-REMOVED-AS-ITS-OWN-STEP-BEFORE-M1 (#781, the earn_then_buy read)
- TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (Step A)
- TCK-20261122-AN-ARENA-OF-PREDATORS-AND-PREY-SHOWS-HOW-ATTACKED-BODIES-REACT
- TCK-20261121-A-SMALL-PLANT-EATER-STARVES-IN-FRONTIER-LIVING-WORLD-WITHOUT-TRYING-TO-FORAGE (e55; stays open)

## Related Docs
- docs/mechanics/01_entity_anatomy.md (Staged Starvation D36, Natural Healing D42)
- docs/world_rules/life-body/survival-needs.md (SURV-02, SURV-07)

## Related Stored Artifacts
- The gate runs 44998631861 and 44998634291 (GitHub); testing-planner's notes on ubuntu (town_heal_991_moved_rows.md, sha256 340ef0b4…)

## Related Code Areas
- src/ai/goals/opening_steps.py (earn_then_buy); the strategic objective lifecycle

## Assumptions / Open Questions
- Whether one cause covers all three rows is unknown.

## Durable state, lifecycle and clocks
None.

## Implementation Notes
- 2026-11-22, rpg-designer's read of the #781 v4 stage-2 trace (trace_full_v4_designer_read/read_notes.txt): at a SHOP, `_hunger_arrival` ends the project as a finished sell visit before the meal and work branches (src/engine/building_arrival.py:43-66), so a broke subject never gets its takeable shift and loops. That is a CANDIDATE for FLW/45 human 5 (untried includes WORK_SHIFT and BUY). It is NOT for FLW/42 goblin 30 (untried FORAGE, INN_MEAL, no work), whose candidate stays Step A. The rows merge only if the post-fix gate run removes them.
- 2026-11-29, rpg-planner, from rpg-designer's #995 gate read (drafts/rpg-designer-995-gate-v3-k4-k5-read.md, sha 1554f002, pre-registered 7e4630ad, #715 7250818004; data #715 7250790998): CF/45 e30 is still on the latest measured main (run 46024149444 ac759e0ba, or 45849541788 4af5ef2a3), now dying at t4012 with CARRIED_FOOD and SCAVENGE untried, not the t3618 FORAGE/INN_MEAL/SCAVENGE in the known entry. It's the same row (world, seed, id), so this ticket still covers it. HARD pending stability: as a known fail it wasn't rerun, so the post-3b gate run must rerun it. The known entry in tools/test_architecture/rpg_gate_known.yaml should record the new tick and untried set (testing-planner).
- 2026-11-29, owner #715 7250880175: HARD M1 ("Both in M1"), queued after 3b and the newborn-flee HARD; the final classification comes from the post-3b gate run. LMM confirmed: 46024149444 on ac759e0ba, V3 on all 15 cells (#715 7250877059).

## Test Summary
- Not executed here: no code or test changed. Evidence: rpg-designer's final K4/K5 read (.claude/handover/drafts/rpg-designer-k4-k5-final-read.md, sha256 5cd36047) and rpg-planner's gate read (/mnt/data2/rpg-measure/post_3b_gate/post_3b_gate_read.md, sha256 61b38d8a). EXECUTED: the verdict lines and checkout refs of the two same-SHA runs, both 'green pass=108 fail=0 drift=0 unstable=0 stale=280 no-data=0'. Confirmed per cell by the 18 gate docs of the two runs (#715 7269352202, the ubuntu lead, executed): V3 = 0 violations in 15 of 15 cells in both runs (108 = 7 validity rows x 15 cells + V7 x 3 worlds, as counted).

## Files Changed
- `agent-working/stored_artifacts/TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM/investigation.md`
- `agent-working/stored_artifacts/TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM/plan.md`
- `agent-working/stored_artifacts/TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM/test_plan.md`
- `agent-working/tickets/done/TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM.md`
- `tools/test_architecture/rpg_gate_known.yaml` (the three V3 entries removed, once, in this change)
- `docs/REGISTRY.yaml`

## Completion Summary
NOT REPRODUCING: all three rows, frontier_living_world s45 e5, crowded_frontier s45 e30 and frontier_living_world s42 e30 are absent on main a6500f95e in the gate runs 46349547413 and 46351293965 (GitHub Actions, rpg-gate-report, both on main a6500f95e). This is not a fix. Its scoped known entry (rpg_gate_known.yaml, three cases) is removed in the same change; the owning ticket may not be in done/ while an entry names it (tests/unit/tools/test_known_reds.py). The ticket reopens if a row returns.
- Evidence: rpg-designer's final K4/K5 read (.claude/handover/drafts/rpg-designer-k4-k5-final-read.md, sha256 5cd36047) and rpg-planner's gate read (/mnt/data2/rpg-measure/post_3b_gate/post_3b_gate_read.md, sha256 61b38d8a). EXECUTED: the verdict lines and checkout refs of the two same-SHA runs, both 'green pass=108 fail=0 drift=0 unstable=0 stale=280 no-data=0'. Confirmed per cell by the 18 gate docs of the two runs (#715 7269352202, the ubuntu lead, executed): V3 = 0 violations in 15 of 15 cells in both runs (108 = 7 validity rows x 15 cells + V7 x 3 worlds, as counted).
- Limits: NOT FIXED and no change is credited. The cause of the original rows was never read. Not attributed: the worlds fork at tick 2, and #1025, #1026, #1027, 3b (#1024) and others lie between the runs that showed the rows and a6500f95e. stale=280: outcome and balance rows were not judged. The 18 gate docs of the two runs are equal as parsed JSON (#715 7269352202, the ubuntu lead, executed); final hashes were not compared. CF/46 e25 and CF/45 e30 were already absent at 937a8af59 (designer addendum 4189fe35), so 3b did not remove them. Attribution: none. The row may return on a different head: its known entry is removed in this change, so a returning V3 fail reads UNOWNED and the gate goes red.
- Closed 2026-11-30 by rpg-implementer under rpg-planner's dispatch (hand-orchestrated, path reason investigation_only).
