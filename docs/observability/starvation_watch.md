---
status: active
layer: observability
authority: P1
audience: developer
---

# Starvation watch (gate row V9)

A grade cannot see a body that sits at maximum hunger for thousands of ticks without eating or dying: no event fires while a value stays pinned, and a starving death is slow by design (`src/engine/starvation.py`, `death_ticks` 6000 from the starving line, hunger 95). The watch makes it visible in the run's event data (owner decision #1093 7608108357).

## What is counted

The run ledger (`src/observability/run_ledger.py`, `RunLedger._count_starving`) keeps, per living body, the run of consecutive ticks at or above `STARVING_LINE` with no meal. A **meal** is a hunger drop of at least `meal_min_drop`, or any drop with an accepted transfer in the same tick. A meal, falling below the line or death ends the run. A run longer than `stuck_ticks` flags the body; the flag stays after the run ends.

The closing tally (`rpg_gate_ledger_tally`) carries a `starving` section: `stuck_ticks`, `meal_min_drop`, `stuck_count`, up to five `stuck_examples` (entity, kind, group, ticks, how the run ended, transfers accepted and rejected, search cells marked since the run began), and per kind group `starving_ticks`, `meals`, `longest_streak`.

## Gate row V9

`rpg_gate_metrics` emits `V9` from that section: `violations` = `stuck_count`, the examples carried as they are. What a flagged body tried is **reported next to it, never an excuse**: the S2b-i crowded_frontier orcs searched by day and still sat at hunger 100 for about 3100 ticks. V3 (a starvation death beside an untried way) stays its own row. A tally written without the watch settings has no `starving` section, so V9 is omitted and the harness reads it as no-data, never as zero.

V9 is **not yet in the gate config's `required_validity`**: adding it (with its kernel positive in `kernel_positives.yaml`) makes the current gate baseline stale by design, so it waits for a gate re-baseline run. The kernel positive exists already: `tests/integration/observability/test_a_body_starving_without_a_meal_is_counted_by_the_gate_through_the_real_kernel.py`.

## Settings

`config/simulation_quality/starvation_watch.yaml`: `stuck_ticks` 1500 (a planner default, a quarter of `death_ticks`) and `meal_min_drop` 1.0. Read once at run start by the observability reset; a missing or invalid file is logged and V9 reads as no-data.
