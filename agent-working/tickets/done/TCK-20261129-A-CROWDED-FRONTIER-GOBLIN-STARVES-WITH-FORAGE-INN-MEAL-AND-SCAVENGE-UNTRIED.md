---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED
phase: done
date: 2026-11-29
tags: [lifecycle]
---

# TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED

## Title
A goblin in crowded_frontier (seed 46, entity 25) starves at t2635 with FORAGE, INN_MEAL and SCAVENGE untried; the cause is unread

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-29. HARD (SURV-06), from rpg-designer's PROVISIONAL #995 gate read:
- the read: drafts/rpg-designer-995-gate-v3-k4-k5-read.md, sha 1554f002;
- pre-registered as 7e4630ad, #715 7250818004;
- the data: the ubuntu lead's rows, #715 7250790998.

The row (inspected, from the lead's comment): crowded_frontier, seed 46, entity 25, goblin, starves at t2635 with FORAGE, INN_MEAL and SCAVENGE untried.
- It's on the latest measured main: run 46024149444 on ac759e0ba, or run 45849541788 on 4af5ef2a3; both show it.
- It was stable on the 4af5ef2a3 rerun (0 unstable).

Why it's HARD (designer, inspected at ac759e0ba):
- The gate's untried list is already filtered for what the body can use (src/ai/goals/ways.py:47-62):
  - FORAGE and SCAVENGE appear only when the body's diet opens that step;
  - INN_MEAL appears only when an inn is in range and `admits(entity, "EAT")` passes (src/engine/service_admission.py:73-85);
  - no faction rule refuses a service there.
- So every untried way was usable.

No existing ticket covers it (designer's overlap scan, confirmed by rpg-planner; search_docs, graphify, todos):
- TCK-20261122-THREE-STARVING-BODIES explicitly excludes a fourth row.
- TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT doesn't fit: FORAGE is open here.
- TCK-20261125 (earn early) doesn't fit: FORAGE and SCAVENGE need no money.
- TCK-20261109 (crowded hero), TCK-20261021 (crowded service door) and TCK-20261030 (sleep over hunger) name no such row.
- K5 (TCK-20261115) is a candidate cause for INN_MEAL only. It's decided by the trace below.

## Scope
1. **Timing first (designer recommendation, SKIPPABLE):** wait for the gate run on main after PERC-02b (3b) merges (an owner ask via the lead). 3b changes what decisions see.
   - If e25 is gone there: this ticket closes as NOT REPRODUCING, citing that run, and K5 moves post-M1.
   - If it still fails: go on to step 2.
2. **One read-only trace of crowded_frontier s46 e25** on that head. It's its own S9, scoped by rpg-planner. It answers by fields:
   - (a) Is the body's walk target reset on a town tile before it reaches the inn (the K5 mechanism)? Yes → K5 HARD on this row. No → K5 moves post-M1.
   - (b) Why are FORAGE and SCAVENGE never taken: the project, objective and step held from the last meal to death.
3. Fix as the read rules, with a test that builds the same shape (a hungry goblin with a usable FORAGE or SCAVENGE way in reach) and asserts a food way is tried before death.

## Out of Scope
- CF/45 e30. It stays with TCK-20261122-THREE-STARVING-BODIES.
- K4's own rows. They're not reproducing and close under TCK-20261103-TWO-UNOWNED-V3-STARVATIONS.
- Predation or food balance.

## Acceptance Criteria
- The fresh post-3b gate run decides whether the row reproduces, with a same-SHA rerun for stability.
- If it reproduces: the trace names the step that holds the body (file:line, executed), and K5's question (a) is answered.
- After the fix, the gate run shows the row gone, or re-attributed with a cause.

## Related Tickets
- TCK-20261115-THE-GO-TO-TOWN-STEP-RESETS-THE-WALK-TARGET-ON-A-TOWN-TILE (K5; the original traced case was crowded s46 e4, the same world and seed)
- TCK-20261103-TWO-UNOWNED-V3-STARVATIONS-APPEARED-ON-MAIN-WITH-THE-RETREAT-FIX (K4)
- TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM
- TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (3b; the fresh run comes after it)
- overlap scan: search_docs ("goblin starves crowded_frontier untried FORAGE INN_MEAL SCAVENGE V3") and graphify ("starvation untried ways goblin forage scavenge inn meal"). The hits are the starvation-record, H6 and SURV-07 tickets (done) and the todos above. None names this row.

## Related Docs
- docs/world_rules/life-body/survival-needs.md (SURV-02, SURV-06, SURV-07)
- docs/mechanics/01_entity_anatomy.md (Staged Starvation D36)

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-995-gate-v3-k4-k5-read.md (1554f002), rpg-designer-995-gate-v3-k4-k5-read-preregistration.md (7e4630ad)
- the gate runs 46024149444 and 45849541788 (GitHub Actions)

## Related Code Areas
- src/ai/goals/ways.py, src/ai/goals/opening_steps.py (_forage_step, _scavenge_step), src/engine/service_admission.py, src/observability/starvation_record.py

## Assumptions / Open Questions
- M1 status, settled: HARD M1 (owner #715 7250880175, "Both in M1"). It's queued after 3b and the newborn-flee HARD, and the final classification comes from the post-3b gate run.
- The gate documents carry no project or step fields, so the cause can't be read from the gate alone. That's why step 2 needs a trace.

## Durable state, lifecycle and clocks
- To be stated at plan time.

## Implementation Notes
- 2026-11-29, the LMM is confirmed (ubuntu lead, #715 7250877059): run 46024149444's V3 rows were computed from its own ac759e0ba shards, and only the confirming rerun was skipped. V3 ran on all 15 cells: 13 pass, 2 fail (CF/46 e25 and CF/45 e30). e25's stability comes from the 4af5ef2a3 rerun (0 unstable).

## Test Summary
- Not executed here: no code or test changed. Evidence: rpg-designer's final K4/K5 read (.claude/handover/drafts/rpg-designer-k4-k5-final-read.md, sha256 5cd36047) and rpg-planner's gate read (/mnt/data2/rpg-measure/post_3b_gate/post_3b_gate_read.md, sha256 61b38d8a). EXECUTED: the verdict lines and checkout refs of the two same-SHA runs, both 'green pass=108 fail=0 drift=0 unstable=0 stale=280 no-data=0'. Confirmed per cell by the 18 gate docs of the two runs (#715 7269352202, the ubuntu lead, executed): V3 = 0 violations in 15 of 15 cells in both runs (108 = 7 validity rows x 15 cells + V7 x 3 worlds, as counted).

## Files Changed
- `agent-working/stored_artifacts/TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED/investigation.md`
- `agent-working/stored_artifacts/TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED/plan.md`
- `agent-working/stored_artifacts/TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED/test_plan.md`
- `agent-working/tickets/done/TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED.md`
- `tools/test_architecture/rpg_gate_known.yaml` (the three V3 entries removed, once, in this change)
- `docs/REGISTRY.yaml`

## Completion Summary
NOT REPRODUCING: the row crowded_frontier s46 e25 (a goblin, t2635, FORAGE, INN_MEAL and SCAVENGE untried) is absent on main a6500f95e in the gate runs 46349547413 and 46351293965 (GitHub Actions, rpg-gate-report, both on main a6500f95e). This is not a fix. This closes at its step 1: the row is absent in a covered cell in both runs, so there is no trace and no cause read.
- Evidence: rpg-designer's final K4/K5 read (.claude/handover/drafts/rpg-designer-k4-k5-final-read.md, sha256 5cd36047) and rpg-planner's gate read (/mnt/data2/rpg-measure/post_3b_gate/post_3b_gate_read.md, sha256 61b38d8a). EXECUTED: the verdict lines and checkout refs of the two same-SHA runs, both 'green pass=108 fail=0 drift=0 unstable=0 stale=280 no-data=0'. Confirmed per cell by the 18 gate docs of the two runs (#715 7269352202, the ubuntu lead, executed): V3 = 0 violations in 15 of 15 cells in both runs (108 = 7 validity rows x 15 cells + V7 x 3 worlds, as counted).
- Limits: NOT FIXED and no change is credited. The cause of the original rows was never read. Not attributed: the worlds fork at tick 2, and #1025, #1026, #1027, 3b (#1024) and others lie between the runs that showed the rows and a6500f95e. stale=280: outcome and balance rows were not judged. The 18 gate docs of the two runs are equal as parsed JSON (#715 7269352202, the ubuntu lead, executed); final hashes were not compared. CF/46 e25 and CF/45 e30 were already absent at 937a8af59 (designer addendum 4189fe35), so 3b did not remove them. Attribution: none. The row may return on a different head: it has no known entry, so a returning V3 fail reads UNOWNED and turns the gate red.
- Closed 2026-11-30 by rpg-implementer under rpg-planner's dispatch (hand-orchestrated, path reason investigation_only).
