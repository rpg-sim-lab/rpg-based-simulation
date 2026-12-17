---
status: active
layer: observability
authority: P1
audience: developer
---

# Starvation watch (gate row V9)

A grade cannot see a body that sits at maximum hunger for thousands of ticks without eating or dying: no event fires while a value stays pinned, and a starving death is slow by design (`src/engine/starvation.py`, `death_ticks` 6000 from the starving line, hunger 95). The watch makes it visible in the run's event data (owner decision #1093 7608108357).

## What is counted

The run ledger (`src/observability/run_ledger.py`, `RunLedger._count_starving`) keeps, per living body, the run of consecutive ticks at or above `STARVING_LINE` with no meal. A **meal** is a hunger drop of at least `meal_min_drop`, or any drop with an accepted *food* transfer (carried food, a body, the inn, a food node: `EAT_SOURCES`) in the same tick; a purchase or a wage plus a tiny drop is not a meal. A meal, falling below the line, death, or the body leaving the state (`gone`) ends the run. A run longer than `stuck_ticks` flags the body and opens its own **episode record**, written only while that run is open: a later run never rewrites it, and a body can have several episodes (V9 counts bodies).

The closing tally (`rpg_gate_ledger_tally`) carries a `starving` section: `stuck_ticks`, `meal_min_drop`, `stuck_count`, up to five `stuck_examples`, one per episode (entity, kind, group, `since`, `ticks`, how it ended: open, meal, below_line, died or gone, food transfers accepted and rejected, and `remembered_swept_cells`: the cells in the body's swept-cell memory dated since the run began, read from memory, no new counting; limit: a night search mark is stored with an earlier tick and is missed until the run is 2100 ticks old, TCK-20261212-A-NIGHT-SEARCH-MARK-IS-BACKDATED-SO-THE-STARVATION-WATCH-MISSES-IT-AND-A-FULL-MARK-MAP-EVICTS-IT-FIRST), and per kind group `starving_ticks`, `meals`, `longest_streak`.

## Gate row V9

`rpg_gate_metrics` emits `V9` from that section: `violations` = `stuck_count`, the examples carried as they are. What a flagged body tried is **reported next to it, never an excuse**: the S2b-i crowded_frontier orcs searched by day and still sat at hunger 100 for about 3100 ticks. V3 (a starvation death beside an untried way) stays its own row. A tally written without the watch settings has no `starving` section, so V9 is omitted and the harness reads it as no-data, never as zero.

V9 is **not yet in the gate config's `required_validity`**: adding it (with its kernel positive in `kernel_positives.yaml`) makes the current gate baseline stale by design, so it waits for a gate re-baseline run. The kernel positive exists already: `tests/integration/observability/test_a_body_starving_without_a_meal_is_counted_by_the_gate_through_the_real_kernel.py`.

## Settings

`config/simulation_quality/starvation_watch.yaml`: `stuck_ticks` 1500 (a planner default, a quarter of `death_ticks`) and `meal_min_drop` 1.0. Read once at run start by the observability reset; a missing or invalid file is logged and V9 reads as no-data.

## Milestones and events (PR B)

`stuck_ticks` must be at least 4 (the settings file is refused below that: a quarter milestone needs room below K). The run ledger emits `starving_ticks_milestone` when a run reaches `ceil(K/4)` ticks and at each whole multiple of K. The hunger events (`meal_eaten`, `hunger_weakened_entered`, `hunger_starving_entered`) and `body_died` are read from every body in the state each tick (`src/observability/extraction/bodies.py`), including a body with no entity update (passive hunger accrual) and a body that just appeared at or above a line; `body_died` carries the cause from the one function the run ledger's death tally also uses. Follow-ups, not done here: re-entry around the starving line after a small meal emits a new "entered" event each time (bounded by meals); the watch settings are a module-level holder set at run start, so a direct `EventExtractor.extract` call outside a kernel run sees whatever the last run set (pass them explicitly later).

## Report-only event reads

The gate's metric module also emits `class: report` rows from the run ledger: `R1.adds` (entities added per kind group and spawn source, births among them) and, per group, `R2.meals` and `R2.body_days` (living body-ticks over 2400): meals per body-day is the first over the second. No drift band, no verdict, never recorded in a baseline; they are only in the per-seed JSON documents, not in the gate report; deaths by group and cause are the outcome row `O2.deaths`.
