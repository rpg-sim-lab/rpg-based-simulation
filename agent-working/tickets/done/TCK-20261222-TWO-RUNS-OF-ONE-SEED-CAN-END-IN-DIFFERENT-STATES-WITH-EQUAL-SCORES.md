---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES
phase: done
date: 2026-12-22
tags: [determinism]
---

# TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES

## Title
Two runs of one seed can end in different states with equal scores

## Status
DONE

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
- [x] Both writers keep first-seen order and drop duplicates (no set in between), with no sort that hides the transaction order.
- [x] Every other place in `src/` where a set of strings becomes a list or tuple that reaches state is listed in the ticket: fixed here if it is the same one-line shape, filed otherwise.
- [x] The engine fingerprint of the anchor runs is unchanged.
- [x] Runs of both keys under different PYTHONHASHSEED values end with one `end_state_hash`.
- [x] A test fails on the old code and passes on the new.

## Related Tickets
- TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN
- TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY

## Related Docs
- docs/engine/deterministic_execution.md
- docs/guidelines/intentional_divergences.md (2.141, an earlier hash-seed fix)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES/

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
Same seed and same inputs must give the same state. Here the scores repeat but the state does not, so the engine's own fingerprint would not show it. The writers were `src/core/updates.py:537` and `src/engine/economy.py:59` (lines as fixed).

## Approach
Diff the end states first, then fix the one writer.

## Revert Path
Revert the PR.

## Implementation Notes
- `StateUpdate.merge_many` and `ResourceTransactionSystem.resolve_all` hold the transaction ids as dict keys instead of a set. Nothing is sorted.
- The four removal id lists in `merge_many` (`entities_remove`, `ground_items_remove`, `corpses_remove`, `scars_remove`) hold ints (`LocalScarState.id` is an int) and stay sets.

### Set-to-order sites in `src/` (AC3)
Found by an AST sweep for iteration and conversion of locally built sets (`observability/` and `lab/` excluded), plus a grep of set-typed annotations and set-typed state fields. By reading, not executed. The sweep does not follow a set through a return value or an unannotated parameter. No other site of the same defect was found, so nothing is filed.

| Site | Why it does not carry hash order into state |
|---|---|
| `systems/strategic_systems/blocker_lifecycle.py` (resolved blocker ids) | String ids. The list order reaches only the appended copies and the removal list of one update; `intelligence.py` sorts blockers before use. |
| `core/group_update_merge.py`, `engine/pipeline_phases/groups.py`, `systems/world_systems/groups.py` | Int ids. |
| `core/dirty.py`, `engine/apply_plan.py`, `engine/pipeline_phases/occupancy.py`, `api/read_model_cache.py` | Int ids. |
| `domains/culture/deriver.py` | Set of region ids becomes dict key order in `CampaignState.region_cultures`; serialization and the bridge into the episode state both iterate it `sorted`. |
| `domains/culture/applicator.py`, `progression/leveling.py`, `domains/world_emergence/quest_grammar.py` | Order-free (same result in any order: tag counts, one skill's bonus, membership). |
| `engine/military_conflict.py` | Sums region centre halves, which add exactly in any order. |
| `engine/tactical.py` (learned skills) | Ties are broken by id. |
| `core/state.py`, `domains/campaigns/` (set-typed identity fields), `platform/spatial_hash.py`, `domains/world_emergence/models.py` | Sorted. |
| `world/perception/gate.py` | Transient signal dict, not state. |
| `testing/scenario_runner.py` (`detected_route_families`), `worldassembly/resolver.py` (error message), `rendering/`, `api/agent_ops_dashboard/` | Report, message or view output, not state. |

## Test Summary
All executed on head `fd70ab489` (host kit q291, output `/mnt/data2/rpg-measure/txn-order/out_run2`):
- `tests/unit/resource/test_processed_transaction_ids_keep_first_seen_order.py`: fails on the base `src/`, passes on head.
- Tests: 3639 passed, 4 skipped. Code health gate rc 0. Mypy gate rc 0 with empty output, which is what it prints when there is no new error.
- `urban_political` seed 42 at 1,000 and 2,000 ticks under `PYTHONHASHSEED` 1, 2, 3: one `end_state_hash` per key, equal to base at seed 1. Engine fingerprint unchanged.
- Anchor runs (CI run 51218453328, kit `f68cd8f60c3512b5e891a417402a9ec8d8eb8ee4`, base `c43df02e09b01b8f5550a2b6137c0558561d3403`, head `c5c783703ee8add136bd8e069f1ee1c9292f5b50`, `PYTHONHASHSEED=0`, `--audit-mode`): 81 of 81 keys run on each arm, 81 of 81 `fingerprint_hash` equal, 81 of 81 `end_state_hash` equal.
- Limit: base at seed 1 gave the same state, so these state runs do not show the old defect. The q279 run and the unit test do.

## Files Changed
- `src/core/updates.py`, `src/engine/economy.py`
- `tests/unit/resource/test_processed_transaction_ids_keep_first_seen_order.py`
- `docs/guidelines/intentional_divergences.md` (2.283), `docs/parity_ledger/substrate.yaml` (SUB-405)

## Completion Summary
Both writers of `processed_transaction_ids` keep first-seen order, so the list no longer follows the hash seed. The 81 anchor runs are unchanged. PR opened as a draft; it is offered for merge after the other host's landing window.

