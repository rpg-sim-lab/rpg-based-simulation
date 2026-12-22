---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES
phase: open
date: 2026-12-22
tags: [determinism]
---

# TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES

## Title
Two runs of one seed can end in different states with equal scores

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 4; src 1-150; layers 1

## Request Summary
Found by rpg-implementer on 2026-12-22 (spread run 51050927715, kit 6d40f35d58fa00228c3e174b169b1e0a0ea27291, tree a166462ad). A rerun of the k=1 job under audit_mode repeated `fingerprint_hash`, every pillar and the overall score on 81 of 81 keys, but `end_state_hash` (the kit's full state dump, seed excluded) on only 79. It differs on `urban_political_seed42_1000t` and `urban_political_seed42_2000t`. So some state outside the engine fingerprint does not repeat. A second rerun (k=0, 81 runs, same day) repeated the scores 81 of 81 and the end state 80 of 81; the one that differs is `urban_political_seed42_1000t` again. The cause is not known.

## Scope
- Name the first differing state paths and their writer (host kit q263: two runs with one PYTHONHASHSEED, one with another).
- If it is real state: fix the writer. If it is only an artefact of the dump: say so, fix the dump and close.

## Out of Scope
- Widening the engine fingerprint (TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY).
- The SimQ limits and re-pin.

## Acceptance Criteria
- [ ] The differing paths and their writer are named from an executed run.
- [ ] Runs of both keys under different PYTHONHASHSEED values end with one `end_state_hash`.
- [ ] A test fails on the old code and passes on the new.

## Related Tickets
- TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN
- TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY

## Related Docs
- docs/engine/deterministic_execution.md
- docs/guidelines/intentional_divergences.md (2.141, an earlier hash-seed fix)

## Related Stored Artifacts

## Related Code Areas
- src/engine/checkpoint.py

## Assumptions / Open Questions
- Hash order is a guess, not a finding: CI leaves PYTHONHASHSEED unset.
- Results so far, 2026-12-22 (all executed): q263, three runs of `urban_political` seed 42 at 1,000 ticks with PYTHONHASHSEED 1, 2, 1, had 0 of 43,230 leaves differ. The ubuntu lane ran seed 42 at 5,000 ticks twice (sequential executor, audit mode, PYTHONHASHSEED 0): identical. The nightly batch ran 3 worlds, 8 seeds, 7,200 ticks twice on CI at one head: final hash equal in 24 of 24 cells, but that hash is the engine fingerprint, which does not see everything the full dump sees.
- So the difference has not been reproduced. Next: the full dump with PYTHONHASHSEED unset, and a list of what else the CI spread runs left unpinned (executor, load, shard order).

## Durable state, lifecycle and clocks
Not known until the differing paths are named.

## Problem
Same seed and same inputs must give the same state. Here the scores repeat but the state does not, so the engine's own fingerprint would not show it.

## Approach
Diff the end states first, then fix the one writer.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
