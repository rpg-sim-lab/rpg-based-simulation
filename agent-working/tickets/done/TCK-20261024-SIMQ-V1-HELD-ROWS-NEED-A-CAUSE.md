---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE
phase: done
date: 2026-10-24
tags: []
---

# TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE

## Title
Find the cause of the 36 SimQ rows held at the v1 re-anchor: the routing worlds' decline, urban_political seed 456's early stall, wilderness_survival seed 123 SOCIAL, and 5 pillars that switched on from 0.0

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
rpg-planner's ruling (2026-10-24) on the SimQ re-anchor on baseline v1 (TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1; tables in testing's stored_artifacts) held 31 moved rows, because each shows a possible regression signal and has no proven cause. Attribution (read-only investigation; the anchors were measured at b396080cc, and the window b396080cc..341f700d0 has one SimQ src change, #645's min_events gate):
1. hero_guild_routing_seed42 and simq_routing_test_seed42 (500t and 1000t): several pillars decline together (SOCIAL about 4x down, PROGRESSION more negative, hero_guild_routing_s42_1000t PROGRESSION B->C). Inferred cause: #645's route_search change (div 2.128: node cap 3000, greedy fallback). A routing regression would show exactly here.
2. urban_political_seed456 (500t and 1000t): COGNITION is identical at 500t and 1000t (1.6025), so cognition events stop before t500; FACTION goes 0 -> -0.069. Possible early world stall. Inferred, not proven.
3. wilderness_survival_seed123_200t SOCIAL S->A: cause unknown (candidates: #645 D70 no spawning from nothing; #714 need admission).
4. Five rows went from a committed 0.0 to a grade, and no divergence or disclosure explains them (per-row cause table /mnt/data/scratch-rpg-planner/simq_112_causes.tsv, fits=no): generated_frontier_3_42_seed42_200t AGENCY C(0.0)->B(0.104); simq_scale_stress_seed42_seed42_200t AGENCY C(0.0)->B(0.073); hero_guild_routing_seed123_500t COGNITION C(0.0)->A(1.620), 140 events; simq_routing_test_seed123_500t COGNITION C(0.0)->A(1.149), 100 events; frontier_marches_seed123_200t FACTION C(0.0)->B(0.076), which also contradicts v1 disclosure S4 (faction tension never rises).

## Scope
For each group: inspect the event timeline and route outcomes on the v1 tree (341f700d0) against the pre-change tree (b396080cc or the #645 parent), and name the cause. Then either (a) intended v1 behaviour: release the held rows to the v1 values with the cause stated (rpg-planner rules; designer if a Bible meaning is involved), or (b) a regression: file the fix, and the rows stay held until it lands.

## Guard gap until 2026-11-15
The known-red entries are whole-key (they own the key's test id, not one pillar), so the other, re-anchored pillars of a held key are unguarded until the entries expire on 2026-11-15. One exact corpus test, `test_hero_guild_routing_seed42_1000t_cognition_grade_stability`, reads the held COGNITION row and has its own entry.

## Out of Scope
The other 500 moved rows (ruled 2026-10-24).

## Acceptance Criteria
- Each of the 36 rows has a named cause, and is either released with that cause or held under a named fix ticket.

## Related Tickets
TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1 (testing); TCK-20261019-RECORD-BASELINE-V1.

## Related Docs
docs/guidelines/intentional_divergences.md 2.128; docs/plans/systemic_world/v1_disclosure.md

## Related Stored Artifacts
.claude/worktrees/testing/agent-working/stored_artifacts/TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1/ruling_table.tsv

## Related Code Areas
src/ (route_search; the cognition, faction and social event producers)

## Assumptions / Open Questions
- Runs are short (200t-1000t on corpus worlds), but each still takes its turn on the host.

## Implementation Notes
- 2026-11-23 (OWNER, #715 7097550602, Q2 = h2): #995 (TCK-20261023-FREE-MEAL-REMOVED-AS-ITS-OWN-STEP-BEFORE-M1, the free-meal removal) moves the HELD row hero_guild_routing s42 1000t COGNITION from 2.1021 to 2.6891 (measured at e293a8c71, grade_rows.py ef35c736, audit_mode, deterministic; main 878403208 gives 2.0896, IN). The row stays HELD at its value and owned here until 2026-11-29. This ticket's re-date or resolution MUST account for that move as a named, explained cause, separate from the suspected #645 routing regression this row is held for. Evidence: /mnt/data2/rpg-wt/freemeal-logs/gr_base_878403208.out and gr_fix_e293a8c71.out.
- 2026-11-29, rpg-planner, owner #715 7250856410: the slow_known_reds entry for test_hero_guild_routing_seed42_1000t_cognition_grade_stability is RE-DATED to 2026-12-13. Owner 7097550602 kept the row held. #995 moved it 2.1021 -> 2.6891 (a named, explained cause on #995). The latest measure, 2.6201 on 6331ff211 (testing-planner's report, inspected, not rerun here), is within 2.6% of 2.6891. So the residual against the held anchor 2.102 is #995's move; the held anchor is what's stale. Resolution: re-measure on a main with PERC-02b (3b) merged, then propose an anchor update to the owner, which closes this ticket. Record rule: if the re-measure moves the value more than 20% from 2.6891, it's a NEW drift and goes back to the lead, not under this entry.
- 2026-12-13 (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): the grade anchors of all 81 keys were re-measured on f2c89cdaf. Its held anchor rows are replaced by the new anchors; 2 rows are held by the re-anchor itself (urban_political s123 500t SOCIAL, s42 1000t ECONOMY, owner rpg-planner). Closing this ticket is rpg-planner's call.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Note 2026-10-31 (rpg-planner): stale anchors moved by #769
TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT's sweep (a25619971 vs d914bace7) found 38 rows out of tolerance at the parent; 10 of them (urban_political s456 500t FACTION, PROGRESSION, SOCIAL, INFORMATION; 1000t COMBAT, FACTION, ECONOMY, PROGRESSION, SOCIAL, INFORMATION) also moved under #769. Any re-anchor of a held row here must be based on values after #769 AND after TCK-20261031-A-NEW-GROUP-ID-OVERWRITES-A-LIVE-GROUP, never on a25619971's, and each needs its own cause. The ticket counts 36 rows, the sweep 38 (entries are whole-key); reconcile the 2 at close.

## Disposition
SUPERSEDED

## Disposition Rationale
All grade anchors were re-measured on 2026-12-13 (commit f2c89cdaf) and the slow grade-stability tests were deleted in PR #1344 (commit 0fc9a4713). The causes of the held rows were never named.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE: close, retired
```
