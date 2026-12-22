---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES
phase: implementation
date: 2026-12-22
tags: [determinism]
---

# TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES

## Title
Two runs of one seed can end in different states with equal scores

## Status
INPROGRESS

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
- [x] The differing paths are named from an executed run (q279); the writer is named by reading.
- [ ] Both writers keep first-seen order and drop duplicates (no set in between), with no sort that hides the transaction order.
- [ ] Every other place in `src/` where a set of strings becomes a list or tuple that reaches state is listed in the ticket: fixed here if it is the same one-line shape, filed otherwise.
- [ ] The engine fingerprint of the anchor runs is unchanged.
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
- Hash order was a guess at filing; it is confirmed below.
- Results so far, 2026-12-22 (all executed): q263, three runs of `urban_political` seed 42 at 1,000 ticks with PYTHONHASHSEED 1, 2, 1, had 0 of 43,230 leaves differ. The ubuntu lane ran seed 42 at 5,000 ticks twice (sequential executor, audit mode, PYTHONHASHSEED 0): identical. The nightly batch ran 3 worlds, 8 seeds, 7,200 ticks twice on CI at one head: final hash equal in 24 of 24 cells, but that hash is the engine fingerprint, which does not see everything the full dump sees.
- So the difference has not been reproduced. Next: the full dump with PYTHONHASHSEED unset, and a list of what else the CI spread runs left unpinned (executor, load, shard order).

- CAUSE FOUND 2026-12-22 (host kit q279, executed: head 4ec38720e, six runs of `urban_political` seed 42 at 1,000 ticks, PYTHONHASHSEED unset). One run of six ended with another `end_state_hash` (b72ee95b against d6ea2ba1). Exactly 2 of 43,230 leaves differ: `processed_transaction_ids[11]` and `[12]` hold the same two ids (`wage:2:20000:608`, `wage:22:20000:608`) in swapped order. The engine fingerprint is equal in all six.
- Writer (inspected on main d4b3f3b4c, not executed): `src/core/updates.py` (the world update merge) and `src/engine/economy.py` build the list with `list(<set of strings>)`, and `src/engine/apply.py` extends the state with it. The order of a set of strings follows the hash seed. q263 missed it because two ids land in the same order by chance often enough.
- Effect found so far: the readers only test membership, so no decision changes. The order still reaches durable state.
- This answers the first scope line: it is real state, not an artefact of the dump.

## Durable state, lifecycle and clocks
`AuthoritativeState.processed_transaction_ids`: append-only list, order must follow the order of the transactions. No new field.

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
