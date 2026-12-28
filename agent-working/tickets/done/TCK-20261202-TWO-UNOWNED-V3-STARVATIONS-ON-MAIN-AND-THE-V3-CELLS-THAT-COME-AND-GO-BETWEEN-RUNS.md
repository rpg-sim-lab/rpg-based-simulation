---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS
phase: done
date: 2026-12-02
tags: [regression, root-cause]
---

# TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS

## Title
Two unowned V3 starvations on main, and the V3 cells that come and go between gate runs

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-12-02 on the owner's answer (#1045 7332356365): "Trace ticket, after #1044". Main's gate stays red until this is read. No known entry and no waiver are approved.

Two V3 fail rows are unowned on main (copied verbatim from gate run 46657586458 by the owner, #1045 7332349929; both also in main's scheduled run 46470331002 on bb1e4a661, #669 7286683570):
- crowded_frontier/46: goblin 30 starves at t982 with CARRIED_FOOD, FORAGE, INN_MEAL and SCAVENGE untried.
- frontier_living_world/45: wolf 49 starves at t3191 with HUNT_EAT_RAW untried.

Churn: V3 cells come and go between main's runs (#669, 11-29 to 11-30: crowded_frontier/43, /44, /45, /46 and urban_political/42 appeared and resolved). The same cell names a different body on a different head, for example crowded_frontier/44 goblin 30 at t4330 on bb1e4a661. TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED closed as NOT REPRODUCING (no cause read), and it says such a row may return.

Three more rows of the same kind, added by rpg-planner on 2026-12-13 (issue #1097, run 49025027723, head f737a204d; no cause read):
- crowded_frontier/46: goblin 24 starves at t4498 with FORAGE untried.
- frontier_living_world/44: wolf 48 starves at t4981 with HUNT_EAT_RAW and SCAVENGE untried (probably TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT; unproven).
- frontier_living_world/46: goblin 27 starves at t2297 with BUY, FORAGE, INN_MEAL, SCAVENGE and WORK_SHIFT untried.

One more row, added on 2026-12-25 by rpg-planner's answer (issue #1097, run 51586756071, head 48bcada27; no cause read):
- frontier_living_world/43: spider 35 starves at t4669 with HUNT_EAT_RAW untried (probably TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT; unproven).

## Scope
1. Starts after #1044 merges, alongside the slow-suite triage. Each run needs its own short S9 (lead-planner-u24) and rpg-planner's HOST GO.
2. Read-only traces on main's head at that time, one per row, answered by fields from the last meal to death: the project, objective and step held; which ways were open per tick (ways.py's filtered list); and, for INN_MEAL, the walk target (K5's mechanism).
   - Goblin 30 at s46 dies at t982: early in the run. Check whether it ever ate, and what its hunger was at spawn.
3. Wolf 49 at s45 is already a named row of TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT (open; owner direction #715 7094165498: a bounded hunt, prey slightly easier to catch). This trace only confirms that the cause is still that one. If it is, the row is owned there, by an owner-visible link, not by a known entry. If it isn't, report it.
4. Churn: from the #669 runs, list each V3 row per head (cell, body, kind, tick, untried ways). Say whether the bodies share one shape. The read separates same-sha instability (a same-SHA rerun shows 0 unstable) from head-to-head drift.
5. Each cause found becomes a fix ticket or an owner question. rpg-designer reads the traces first.

## Out of Scope
- Any known entry, waiver or gate-rule change.
- The fix itself (own tickets).

## Acceptance Criteria
- Each of the two rows has a cause read from executed traces, or an executed reason why none can be read.
- The churn table exists with sources.
- Main's next gate run shows each row either gone with a cause or owned by a ticket the owner has seen.

## Related Tickets
- TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT (wolf 49 s45, open)
- TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED (done, not reproducing)
- TCK-20261115-PAST-THE-STARVING-LINE-THE-TACTICAL-STEP-TURNS-AWAY-FROM-A-MEAL-WITHOUT-WEIGHING-HUNGER (K5)
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (#1044; its hunger run, #1045 7311358508)
- overlap scan: search_docs on V3 starvation churn. No open ticket covers the goblin row or the churn.

## Related Docs
- docs/world_rules/life-body/survival-needs.md (SURV-06/07), the M1 epic's gate H6

## Related Stored Artifacts
- Gate runs 46657586458 (dispatch on ea8209ab4) and 46470331002 (main bb1e4a661); #669

## Related Code Areas
- src/ai/goals/ways.py, src/engine/service_admission.py, src/observability/rpg_gate_metrics.py (V3)

## Assumptions / Open Questions
- Whether the two rows are stable on a same-SHA rerun at the trace head. Read first; it decides whether this is drift or instability.

## Durable state, lifecycle and clocks
- None: read-only traces.

## Problem
Main's gate is red on two starvations that no ticket explains.

## Approach
Trace each row read-only on main, have the designer read the traces, then file a fix or an owner question per cause.

## Revert Path
Nothing to revert: no code.

## Implementation Notes
- 2026-12-02, traces executed by lane A (S9 #1045 7332589149, amended 7332644070; script 61dc4b94; facts file /mnt/data2/rpg-measure/v3_trace/v3_trace_result.md 88ff5170; churn table v3_churn_table.md e88065d1). On 86cf9178 both rows reproduce exactly (pre-registered rule: death tick and untried list): goblin 30 t982, wolf 49 t3191; neither ever ate. On b602b8305 (with #1044) neither row is a starvation death (report-only, one seed, no fix claim).
- 2026-12-02, rpg-designer's cause read (drafts/rpg-designer-v3-trace-cause-read-v2.md 4b6a7ea9; INSPECTED from the traces and the source, nothing run):
  - Goblin 30: took raw_meat x5 from a corpse at t851; CARRIED_FOOD open from t895; held it until death while its hunger project stayed pointed at the inn 83 tiles away. Missing: a hunger project re-points to food in hand once it is edible (the shape of #995 case (c)). Before that, a camp-edge project held it to t630 with FORAGE in reach, and fights pinned it at [32,25] from t832 to t980.
  - Wolf 49: not TCK-20261122's shape as the cause (only its last 620 ticks). From escalation at t1900 the switch was lost for about 670 ticks to combat_engage, town_return, guild and resolve_blocker projects, with HUNT/SCAVENGE open at times. A wolf holding guild and town_return projects: the project sources don't ask what the body is.
  - Flags: (1) V3's UNTRIED_STEP for the wolf may be a recorder gap (attempted stays [] through about 600 ticks of pursuit and one attack): check the recorder's definition of a hunt attempt. (2) Neither trace has hp or the death cause; both died below 100 hunger after fights, so starvation vs wounds is NOT SHOWN.
  - Next: trace v2 (hp, role, occupation, faction, death cause, the recorder's trigger), its own S9; then a fix ticket or owner question per cause.
- 2026-12-03, trace v2 executed by lane A on a fresh archive of main 848448ed3 (S9 #1045 7341377485; result recorded 7365239965; script c3ebaee1, launcher a1ebb48c, chain dc234f23; result file /mnt/data2/rpg-measure/v3_trace_v2/v3_trace_v2_result.md bb30e3f3). Rows are read before each tick. Neither row is a starvation death on 848448ed3; no V3 record and no recorder trigger in either cell.
  - Goblin 30 (crowded_frontier s46) dies of COMBAT at t1893, killed by body 37; death ledger HIT 196, STARVATION 5. Its last alive row is hp 1/135 at hunger 100.0, so it was at full hunger when combat killed it. It ate at t971 and t1221.
  - Wolf 49 (frontier_living_world s45) is alive at t4999 (hp 45/45, hunger 69.97) and ate 4 times (t3022 to t4132).
  - The designer's flags (1) and (2) above stay open for the 86cf9178 shape: v2 shows that shape no longer occurs on main, not why it occurred.
- 2026-12-22 (rpg-planner), two more rows of the same kind, read from issue #1097 (scheduled run 50809376361, head d7e2567c0; no cause read, no run repeated). Both are new against run 50616146045 (f294d0dca) and unowned:
  - crowded_frontier/43: orc 37 starves at t4994 with FORAGE untried.
  - frontier_living_world/45: small_plant_eater 52 starves at t1148 with CARRIED_FOOD untried.
- 2026-12-22 (rpg-planner), read from the scheduled run 51061886588 (head 5558e3d30, after #1203; no cause read). The two rows above are gone and two others came, so the cells still move between main commits:
  - crowded_frontier/46: goblin 28 starves at t3872 with FORAGE untried.
  - frontier_living_world/46: wolf 46 starves at t4959 with HUNT_EAT_RAW and SCAVENGE untried.

## Test Summary

## Files Changed

## Completion Summary
Superseded: closed on 2026-12-28 without a build of its own (rpg-planner); the open part moved into TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL. The two rows it was filed for were read and are not starvation deaths. What is left are rows that come and go. Disclosure row G4 now names that ticket as owner. No code was written and no test was run for this closing.

## Disposition
SUPERSEDED

## Disposition Rationale
Merged into TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL. Details in the Completion Summary. Tickets and code read on main 2ce92d372; nothing was run.
