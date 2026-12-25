---
status: historical
layer: systems
authority: P1
audience: agent
ticket_id: TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX
phase: done
date: 2026-12-15
tags: [economy, simulation-quality]
---

# TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX

## Title
Contract completions fell when #1133 merged, and the held-pursuit fix brings them only partly back: trace which bodies' contracts stop completing on the urban seed-42 and frontier keys

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src 0-20; layers 1

## Request Summary
Filed by rpg-planner on 2026-12-15. The held-pursuit P1's acceptance (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, "Contract counts") requires this ticket before the ONE re-anchor if counts do not recover. They recover only partly.

Contract counts from q44 (/mnt/data2/rpg-measure/held-pursuit/simq_v1/b63b86b11-1215-105705/contracts.out, offset 0). The counts are offer_accepted / milestone_completed / completed / expired_offer:

| key | P1 head b63b86b11 | main b18564299 (#1133) | pre-#1133 main 8701f6b36 |
|---|---|---|---|
| urban_political_seed123_500t | 131 366 120 96 | 92 262 89 116 | 87 247 87 148 |
| urban_political_seed42_1000t | 327 945 319 145 | 231 632 210 304 | 407 1214 406 147 |
| urban_political_seed42_200t | 70 101 27 29 | 60 82 19 54 | 95 258 64 25 |
| frontier_living_world_seed42_200t | 153 293 68 56 | 130 252 63 68 | 138 322 77 60 |
| crowded_frontier_seed123_200t | 62 146 41 94 | 51 98 29 105 | 79 186 36 80 |

The P1 head is above #1133 main on every key. Against pre-#1133 it is above on urban123_500t and crowded completions. It is below on urban42_200t (27 vs 64), urban42_1000t (319 vs 406) and frontier (68 vs 77). Expired offers on urban42_1000t and urban42_200t are back near pre-#1133.

The original hypothesis (contract parties held in locked pursuits let offers expire) explains part of the drop: the P1 releases those pursuits and the counts rise. What holds the rest is untraced.

## Scope
1. One trace kit on urban_political_seed42_200t, offset 0, three trees: 8701f6b36, b18564299 and the P1 merge commit. Per tree, list contracts by id: offer, acceptance, each milestone, and the end (completed, expired or other), with the parties' ids. Diff the lists.
2. For each contract that completes on 8701f6b36 and not on the P1 tree, say what its parties did instead over the window: tasks, engagements, deaths. Name the first tick where the two runs differ for those bodies.
3. If the chain is #1133's intended behaviour (engage verdicts no longer given toward bodies nobody may attack), write that down and close with no src change. If it shows a defect, stop and bring the scope to rpg-planner before any fix.
4. Repeat steps 1-2 on urban_political_seed42_1000t only if 200t does not explain the pattern.

## Out of Scope
- Tuning contract values, offer windows or rewards (balance never blocks, owner #715 7186989213).
- The ONE re-anchor itself (TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS). The trace result goes into that ticket's notes.

## Acceptance Criteria
- The urban42_200t completion gap (64 on pre-#1133 against 27 on the P1 tree) is attributed to named contracts, bodies and ticks, or stated as untraced with what was ruled out.
- The result is written in this ticket and linked from the ONE re-anchor ticket before that re-anchor runs.

## Related Tickets
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (acceptance line "Contract counts")
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS
- #1133 (engage-rejected, merged b18564299)

## Related Docs
- docs/mechanics/07_social_political_dynamics.md (contracts)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/held-pursuit/simq_v1/b63b86b11-1215-105705 (q44)
- /mnt/data2/rpg-measure/engage-rejected/simq_sample_v1/ec0e9bdd3-1215-001705 (q31)

## Related Code Areas
- src/observability/extraction/contracts.py
- src/simulation_quality/scorers/social.py
- src/engine/engagement_candidates.py

## Assumptions / Open Questions
- Counts come from one offset per key, so a single-run difference can be noise. The trace is per contract, which removes that doubt for the contracts it names.
- Runs after the P1 merges; it needs the P1 merge commit as the third tree.

## Durable state, lifecycle and clocks
None expected (trace only).

## Problem
Contract completions fell when #1133 merged and recovered only partly with the held-pursuit fix. The remaining cause is untraced.

## Approach
Per-contract diff across three trees on one key, then follow the parties of the lost contracts to the first tick where the runs differ.

## Revert Path
Trace only; nothing to revert unless a later fix is scoped.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DECISION-RECORDED

## Disposition Rationale
Its trace was to precede the one re-anchor, which is closed and since replaced (PR #1230, commit cfef502b2); counts alone are tuning. The completion gap was never attributed.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX: close, retired
```
