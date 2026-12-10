---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS

## Title
A goal-variety baseline on the three gate worlds

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Request Summary
Split out of TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE (A2): its scope item 3 and its second acceptance criterion. A2's PR then closes the tool only, and its order (PR first, baseline after) stays honest. rpg-implementer-2 raised this.

The baseline is also the "before" measure for TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT, so it runs on a main without that fix.

## Scope
- Fresh runs of the 3 gate worlds (urban_political, frontier_living_world, crowded_frontier; tests/simulation_quality/rpg_gate/config.yaml:9-11) at s42, 5000 ticks, on a pinned main sha that holds A2's merged cognition_metrics. Each run writes replay chunks and a canonical state, using the runner from A2's kit (d51a84b69, rebuilt on that sha if needed).
- Run tools/rpg_measure/cognition_metrics on each run.
- Post on #1045: run ids, main sha, S9 id, the class table and the created-vs-current table per world.
- Frozen archive tree, own S9, rpg-planner's HOST GO.
- Clean up own data/runs by id under S12, with the list filed first.
- At closure, also record A2's review: `python3 tools/agent-monitoring/record_review.py --ticket-id TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE --review-ref 1083#7485327845`. This rides here so #1083 is not re-pushed (lead, 2026-12-07).

## Out of Scope
- Any src or tool change.
- Targets or pass lines (B7, the owner's).

## Acceptance Criteria
- The baseline is recorded for 3 worlds, with run ids, the main sha and the S9 id, and posted on #1045.
- The kit is on an evidence branch, cited by sha.

## Related Tickets
TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE; TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT

## Related Docs
tools/rpg_measure/README.md

## Related Stored Artifacts
A2 kit d51a84b69; /mnt/data2/rpg-measure/three-view-kit/

## Related Code Areas
tools/rpg_measure/cognition_metrics.py

## Assumptions / Open Questions
Lane B (rpg-implementer-2), right after A2's PR merges and before the guild-quest fix lands.

## Durable state, lifecycle and clocks
None: measurement only.

## Problem
A2's tool has numbers for one replay only. There is no per-world baseline to compare changes against.

## Approach
Run the 3 gate worlds on a pinned main and apply the tool to each.

## Revert Path
None needed: no code change.

## Implementation Notes
Run on 2026-12-08 under S9 #1045 7503733497 and full-run record 7504957081.
- main `64a9bd5e4d5a29758bc0cd7ee0ca3699095edb7a` (a git archive; includes the known-places writer of #1081).
- Kit: `evidence/goal-variety-baseline-kit` at `087d77f506b737b18de587551886de34e0933f7e`, not A2's d51a84b69.
- Runs: `gv_urban_political_42_5000t_tree`, `gv_frontier_living_world_42_5000t_tree`, `gv_crowded_frontier_42_5000t_tree`.
- Results posted on #1045, comment 7505307378.
- The runs wrote no `data/runs` entry, so there was nothing to clean under S12. The run trees under `/mnt/data2/rpg-measure/goal-variety-baseline/` are kept for the guild-quest comparison and a party-follower probe; deleting them is not part of this ticket.

## Test Summary
No code change, so no test run. The 200-tick smoke and the full run exited 0; both controls (spy exit 4, reader exit 2) held; the frozen tree did not change. For each world the deaths in the metrics equal final entities minus alive bodies in the canonical state.

## Files Changed
This ticket and the closure records. No `src/`, `tools/` or test file.

## Completion Summary
Goal time for urban_political / frontier_living_world / crowded_frontier (seed 42, one run each): survival 29.4 / 16.5 / 13.2 %, ambition 1.3 / 0.6 / 1.3 %. Quest projects created / ever current: 15/0, 17/0, 8/0. Bodies holding one goal kind: 2 of 34, 15 of 63, 2 of 39. No target is set.
