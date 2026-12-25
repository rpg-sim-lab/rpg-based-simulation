---
status: historical
layer: performance
authority: P2
audience: agent
ticket_id: TCK-20261130-FRONTIER-PER-BODY-TICK-COST-IS-18-PERCENT-HIGHER-AFTER-PERC-02B
phase: done
date: 2026-11-30
tags: [performance]
---

# TCK-20261130-FRONTIER-PER-BODY-TICK-COST-IS-18-PERCENT-HIGHER-AFTER-PERC-02B

## Title
On frontier_living_world the per-body tick cost after #1024 (PERC-02b) reads 1.18 times the base; it needs a profile before any change

## Status
DONE

## Disposition
WONT-DO

## Disposition Rationale
A 2026-11-30 speed reading against the base of #1024, one run per arm, flagged as not a bar and not a block; engine optimisation is off.

From `agent-working/lead/rules_in_force.md` at origin/main (b8ad79791):

```
| #715 7277753834 | No rpg/core engine optimisation now; performance findings are flags only | 2026-11-30 | IN FORCE |
```

Never done: the profile, so the 1.18 ratio is neither explained nor ruled out.

Owner approval to close: #1093 8067514804 (2026-12-25).

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30 from rpg-designer's stage 1 follow-up (drafts/rpg-designer-3b-stage1-followup-read.md e05d6a4a; EXECUTED). A FLAG, not a bar and not a block (owner #715 7186989213: perf is a non-functional requirement; the RPG core goes first). For perf-planner.

Measured: frontier_living_world s42, 5000 t, recording OFF, BASE 163cc20eb vs FIX a6500f95e: median seconds per alive active body 0.001450 vs 0.001715 = 1.183, by 500 t block 1.080 to 1.239, nine of ten above 1.10. Raw s/tick 1.203 (stage 1 read 1.157). Population close (mean alive 33.6 vs 32.1). crowded_frontier (0.427) and urban_political (0.630) are not like-for-like and say nothing (the worlds fork).

Limits (the designer's): one world, one run per arm; the FIX run overlapped file reads and the lanes' file work, so 1.183 may read a little high (about 1.14 scaled by the stage 1 raw ratio, still above 1.10); alive bodies is a crude normaliser, and the two worlds still differ in what bodies do. No cause claimed. Candidates, not read: perceived_neighbours per decision site, the sense gate per pair, the coming_for and is_engaged calls (each reads the engagement settings through the warmed catalog), and the engagement hold lookup per pair (named in rpg-planner's #1024 review).

Overlap scan: search_docs (per-tick cost, perceived neighbours, perf) found TCK-20261014-PERF-TICK-COST-GROWTH-INVESTIGATION (done, the growth) and no open ticket for this.

## Scope
1. A profile (cProfile or the repo's perf tooling) of frontier_living_world s42 on FIX and BASE at the same tick window, on a quiet host, with a population count in the same run. Its own S9.
2. Name the top contributors with file and line, and whether each is new in #1024.
3. Only then any change, each with its own ticket and a before/after by the same method.

## Out of Scope
- Any RPG behaviour change, and any change made before the profile.

## Acceptance Criteria
- The profile names where the extra per-body time goes, or shows it isn't there (close NOT REPRODUCING).

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (#1024), TCK-20261014-PERF-TICK-COST-GROWTH-INVESTIGATION

## Related Docs
- docs/performance/tick_cost_growth.md, docs/engine/performance_contract.md

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-3b-stage1-followup-read.md (e05d6a4a); /mnt/data2/rpg-measure/perceived_decisions_stage0/out_designer_followup

## Related Code Areas
- src/engine/perceived_neighbours.py, src/engine/hostility.py, src/engine/tactical_threat.py, src/engine/engagement_hold.py

## Assumptions / Open Questions
- perf-planner decides whether and when; not in the M1 order.

## Durable state, lifecycle and clocks
- N/A.

## Implementation Notes
- 2026-11-30, from the ubuntu lead through lead-planner-u24 (#715 7275368054, executed there; owner choice 7275439822): a sampled profile at 6cfa69591, audit mode only, provisional, one sampled and one unsampled run per world (frontier s42, crowded s46), loaded host. Perception files are in 4.1% and 5.5% of tick samples. With no before/after run, that neither explains nor rules out the +18% here. The profile's main cost was the state fingerprint in audit mode (41.8% and 38.6% of the tick), filed separately as TCK-20261130-STATE-FINGERPRINT-COSTS-40-PERCENT-OF-THE-AUDIT-TICK.

## Test Summary

## Files Changed
none (closed with no implementation).

## Completion Summary
Closed with no implementation (WONT-DO), 2026-12-25; see Disposition Rationale.
