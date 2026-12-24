---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES
date: 2026-12-24
tags: [testing]
---

# Investigation (source read only: inspected, nothing run)

## Replay
- `tools/rpg_measure/replay_reader.iter_updates` yields `(tick, update)`. Unchanged fields are null; an entity with no change is absent;
  `task.payload_set` replaces the whole payload (`src/engine/patches.py:690`).
- The replay is written already (`data/runs/<run_id>/chunk_NNNN.json` + `manifest.json`) and deleted by the harness parent after the child, so
  `compute` can read it. Recorded sizes at 5,000 ticks: 266-479 MB; 7,200 ticks is extrapolated to 0.4-0.7 GB per cell, not measured.
- **The replay is not the whole applied change.** `end_overwritten_move` (`src/engine/candidate_selector.py:363`) ends a held ENTITY_MOVE when
  the movement mode changes with no task decided, after the replay is emitted.
- Starting tasks and positions are not in the replay; a recompile of the world gives them, as `rpg_gate_metrics.compute` does.

## The four rows
- `src/observability/rpg_gate_metrics.py`: `_check_food_source` (:287), `_check_meat_books` (:293), `_check_minted_coin` (:339),
  `_check_unsourced_adds` (:347). Each returns `(count, examples)`; count > 0 is a break. Input is the closing ledger in
  `simulation_events.jsonl` (`_read_events` :149, `_channel` :162), the final state and `meat_decayed_quantity`. No spy or env flag to install.
  They can be imported from tools with no copy and no src change (private names).

## Hash seeds
- The harness sets `PYTHONHASHSEED="0"` for its child (`rpg_gate_harness.py:158`). Editing harness files changes `harness_hash` and makes the
  gate baselines stale. The child command (`python -m <RUN_MODULE> run ...`) can be called with our own environment instead.
- `CanonicalStateHasher` (`src/engine/checkpoint.py:196`) leaves out terrain, town_entity_ids, the next-id counters, rejection_registry,
  pressure_signals, feature_flags, processed_transaction_ids, entity timelines and strategic profile, among others.
- No tool compares whole-world state across hash seeds today. Replay chunks write string sets in hash order, so bytes cannot be compared.

## Time
- Wall seconds per cell are recorded (`.cost.json`). There is no usable per-tick time: `audit_mode` zeroes the timing signals.
