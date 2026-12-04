---
status: active
layer: performance
authority: P2
audience: developer
tags: [performance, benchmarking, regression]
---

# Where the tick cost grew, and what to fix first (TCK-20261014-PERF-TICK-COST-GROWTH-INVESTIGATION)

**Current figures for the gate worlds after H1 and H2 are in section 9 (2026-11-16); sections 1 to 8 are the 2026-10 investigation, from before both fixes and the 10-25 venv sync, and are not comparable with section 9 in milliseconds.** **Status: PROVISIONAL evidence.** Measurement only: nothing in `src/` outside `src/perf/` was changed. Every number comes from one run on one loaded development VM (6 vCPU, 1-minute load 1.2 to 6.4, `py-spy` at 250 Hz), so **absolute milliseconds are inflated** (about 2x a CI runner) and **the comparisons below are phase shares within a run**, which a uniform sampling overhead does not bias. `py-spy` overhead is not resolvable below the roughly 18 % run-to-run noise of this host (measured: 0.94 and 1.04 at 250 Hz, `investigation.md` in the ticket's artifacts). Nothing here is a baseline or a capacity claim.

## 1. What was held fixed

| contract | how (no `src/` edit) | holds fixed | still moves |
|---|---|---|---|
| **pinned** (the reference) | `Kernel(..., governor=PinnedNormalGovernor())` | the RuntimeMode (always NORMAL) | other wall-clock inputs outside `audit_mode`: the mid-tick budget throttle's wall-clock reading (report-only since DEV-014), the queue and worker wall-clock signals, the scheduler's tick-time inputs |
| canonical | `canonical_variant(PROD_LARGE)` | the governor reads a modelled cost, so the mode sequence is host-independent | the measured tick ms (telemetry) |
| live | the profile as `profile_tick.py` ran before | nothing | the governor |
| audit | `audit_mode: True` | NORMAL, but **adds** fingerprint and dirty-set work | used only to see what audit adds |

Tools: `python3 tools/perf/profile_tick.py --scenario <s> --entities <n> --contract <c> [--world <corpus world>]` (the `--contract`, `--world` and `--sampler none` options and a peak-RSS field were added for this ticket), `tools/perf/profile_diff.py`, and a standalone runner for old trees. Each profile's `phases.md` records commit, host cores, loadavg, contract and (for `pinned`) the sentence "pinned fixes the RuntimeMode only". Profiles use `no_replay` and `no_frame_pacing`, like the benchmark harness.

**The contract barely changes the work:** for the same scenario the pinned, canonical and live mean ticks agree within 4 to 12 % (strategic_100: 615, 604, 639 ms; idle_100: 126, 125, 119 ms), so the growth is not a governor artefact. Under canonical, `mixed_200`, `strategic_100` and `movement` at 500 and above leave NORMAL (CONSTRAINED or SURVIVAL), which is the T08 finding; `movement_2000` canonical shows `resolution_overhead` at 40 % (4583 ms) against 13 % pinned, a mode effect I did not investigate.

## 2. Per-scenario phase table (pinned contract; mean ms per tick and share of the tick)

| scenario | mean tick | top phases |
|---|---|---|
| `idle_100` | 126 ms | combat_engagement 43 ms (34 %), collection 33 ms (26 %), resolution_overhead 33 ms (26 %) |
| `combat_10` (`--entities 20`, 10 against 10) | 51 ms | combat_engagement 12 ms (23 %), collection 10 ms (20 %), cooperation 10 ms (19 %) |
| `mixed_200` (140 entities) | 233 ms | cooperation 72 ms (31 %), combat_engagement 50 ms (21 %), resolution_overhead 38 ms (16 %) |
| `strategic_100` | 615 ms | cooperation 365 ms (59 %), resolution_overhead 94 ms (15 %), combat_engagement 48 ms (8 %) |
| `movement_100` / `500` / `1000` / `2000` | 160 / 1611 / 5590 / 10323 ms | combat_engagement 35 % / 61 % / 65 % / 71 % (55 / 989 / 3632 / 7279 ms) |
| corpus `frontier_extended`, ticks 4 to 33 | 105 ms | resolution_overhead 22 %, cooperation 21 %, collection 16 %, advancement 16 % |
| corpus `frontier_extended`, ticks 604 to 643 | 130 ms | **advancement 40 % (52 ms)**, cooperation 16 %, collection 14 % |
| corpus `frontier_marches`, ticks 4 to 33 / 604 to 643 | 107 / 114 ms | cooperation 31 % then advancement 45 % (51 ms) |

`combat_engagement` and `cooperation` are per-entity-pair costs that grow with the population; the corpus worlds change shape with run length because the **event recorder** takes over (section 3, H3). The idle floor is 4.1 ms in May (`20f773dee`) and about 110 ms now; the 30-phase tick has a fixed cost of that order even for idle entities.

**movement scaling.** Whole-tick exponent 1.44 (100 to 500) then 1.80 (500 to 1000); `combat_engagement` 1.80 then 1.88; 1000 to 2000 is about 1.0 for the tick (10 ticks, one run each: rough). A pinned 5000-entity tick is therefore between about 25 s and about 100 s on this host. **No 5000-entity profile was run** (a 33-tick profile would take about an hour). The held ticket's 3.2 s at 5000 entities is not reproducible here (that ticket itself records 3.2 s on one box and 16 s on another for identical code): `build_movement_state` is the same grid builder at `132bf09ca` and today, `combat_engagement` is 2.2 to 3.5 s at 1000 entities in every tree from `132bf09ca` on, and the scale to quote is the curve above.

## 3. Hotspots, ranked, with evidence and the call to rpg

Evidence is the share of all samples whose stack contains the function (inclusive) in `profile.folded`; raw files are under `reports/perf/tick_cost/` (git-ignored) and summarised in the ticket's `investigation.md`.

| rank | where | share | legitimate work or waste | expected saving |
|---|---|---|---|---|
| **H1** | `is_hostile_compat` (`faction.py:206/207/226`) to `project_relation` (`relation.py:75/76/190`), called per entity pair from `CombatEngagementPhase._consider` (`phase.py:310`) and `candidate_selector._adjacent_hostile` / `hostility.perceived_hostile` | 29 to 62 % of the tick in synthetic scenarios (36 % at `idle_100`, 59 % at `movement_1000`); 6 to 20 % in corpus worlds; self-time of the two functions is about 43 % at `movement_500` | **Waste.** The relation of two factions does not change within a tick, yet it is recomputed for every pair, including idle pairs with no line of sight; exponent about 1.8 to 1.9 in entity count | cache the relation per (faction pair, generation) or precompute a faction-pair matrix, and test spatial adjacency before hostility: most of the 35 to 65 % that `combat_engagement` takes in the synthetic scenarios |
| **H2** | `cooperation/providers.py:53 get_candidates` (and `identity_resolver.resolve`, 2 to 15 %) | 43 to 61 % of `strategic_100`, 27 % of `mixed_200`, 10 to 27 % of corpus worlds | **Mostly waste** (a per-entity candidate enumeration rebuilt every tick; #394 already fixed the pending-offer lookup, this is the next cost in the same phase) | index the candidate source once per tick; the largest remaining cost of `strategic_100` (365 ms of 615 ms) |
| **H3** | `EventRecorder.record` (`src/observability/event_recorder.py:213-216`): when the in-memory buffer is full (`max_events` = 5000) **every recorded event scans the whole buffer** to find the lowest-severity oldest event to evict, then `list.pop(index)` | 42.5 % of all samples (53 % inclusive for `_phase_observability`) in the late corpus profile; it is the whole growth of `advancement` from 16 % to 40 to 45 % | **Waste** (O(buffer) per event once the buffer is full; the buffer fills after about 5000 events, so it hits every long run) | O(1) eviction: per-severity deques or a ring buffer; about 40 to 50 ms per tick (35 to 40 %) in long-running corpus worlds |
| **H4** | pydantic model construction on hot internal events (`pydantic/main.py:250 __init__`: 2 to 14 %) and `observability/event_shapers.py` (1 to 6 %) | up to 14 % of `strategic_100` | **Probably waste** (validated construction of events the engine itself just produced) | `model_construct` for internal events, 5 to 10 % on event-heavy ticks |
| **H5** | `resolution_overhead` (12 to 33 % of every tick) | `StrategicIntelligenceSystem.fused_strategic_pass` (`pipeline.py:393`, the `strategic_intelligence` run_phase): 92 to 99.4 % of the residual in every counterfactual run (see "H5 attribution" below) | **Unattributed work, not overhead:** `refine`'s Phase 7 timer is started at `pipeline.py:386` and `t_start` is assigned again at `:431` for the `faction_sentiment` block, so `costs["final_integrity"]` (`:461`) times only `:431-461` (0.1 to 0.33 ms) and the strategic, lifecycle, groups and capacity work before it falls into the residual | rpg: one line (a distinct variable for the faction_sentiment timer) in `src/engine/pipeline.py`; expected effect: `final_integrity` reports the real time and `resolution_overhead` falls to the true dispatch cost; no tick gets cheaper (reported phase costs move, the total is unchanged) |
| **H6** | `spatial_query.nearby_entities` and `cognition.filter_saliency` | 10 % each at `movement_1000` | likely legitimate (the neighbourhood query), but quadratic without a spatial index | not estimated |
| **H7** | cyclic garbage: about 1230 container objects per tick survive in reference cycles (gc object count 118k with the collector on, 242k with it off after 100 ticks) | not a CPU share | **Waste** (see section 5) | fewer cycles per tick lowers collector cost and the memory the benchmark harness accumulates |

**Re-measure after #645 (2026-10-22, PROVISIONAL: shares, single host, `src/` unchanged). The H3 and H4 rows above are the pre-#645 numbers (2026-10-19) and are kept as they were.** Commit `3b5c7b473` (main `81b387aa8`, contains #645), Python 3.13.7, 6 vCPU, `--contract pinned` (fixes the RuntimeMode only), PROD_LARGE, seed 42, py-spy 250 Hz, 3 serial runs per workload under `systemd-run` MemoryMax=3G, loadavg1 at start 0.75 / 1.11 / 0.98 (H3) and 1.18 / 1.07 / 1.12 (H4). Commands: H3 `profile_tick.py --world frontier_extended --warmup 600 --ticks 40 --contract pinned`; H4 `profile_tick.py --scenario strategic --entities 100 --warmup 10 --ticks 40 --contract pinned`. Inclusive share of all kept samples, runs 1 / 2 / 3, median and range:

| Item | Frame | Run shares (%) | Median | Range |
|---|---|---|---|---|
| H3, `frontier_extended` | `EventRecorder.record` (`event_recorder.py:172`), includes `_bound_buffer` and `_eviction_index` | 0.69 / 0.76 / 0.56 | **0.69 %** (was 42.5 %) | 0.56 to 0.76 |
| H3 | `_bound_buffer` (`:233`, eviction branch) | 0.17 / 0.15 / 0.19 | 0.17 % | 0.15 to 0.19 |
| H3 | `_eviction_index` (`:250`) | 0.17 / 0.15 / 0.00 | 0.15 % | 0.00 to 0.17 |
| H4, `strategic_100` | `event_shapers.py` (inclusive) | 0.97 / 1.59 / 1.18 | **1.18 %** (was 1 to 6 %) | 0.97 to 1.59 |
| H4 | `pydantic __init__` under an `event_shapers` or `event_recorder` frame | 0.44 / 0.71 / 0.65 | **0.65 %** | 0.44 to 0.71 |
| H4 | `EventRecorder.record` | 0.32 / 0.21 / 0.20 | 0.21 % | 0.20 to 0.32 |
| H4 (context) | all `pydantic __init__` (any caller) | 7.15 / 7.72 / 6.65 | 7.15 % | 6.65 to 7.72 |

- **Eviction path after #645:** `record` (`event_recorder.py:213`) calls `_bound_buffer` (`:233`), which calls `_eviction_index` (`:250`). `_eviction_index` takes the lowest present severity from the per-severity counts (`:260` to `:263`) and then scans only to the first event of that severity (`:265` to `:266`), and `_bound_buffer` removes it with `self.events.pop(evict_index)`. The whole-buffer scan on every event is gone. What remains is O(position of the oldest lowest-severity event) plus a `list.pop` memmove, plus `sum(self._sev_counts.values())` per eviction (`:256`). The buffer was full: eviction frames appear in the stacks of all three H3 runs (`_eviction_index` in runs 1 and 2, one stack each, leaf `:266`; `_bound_buffer:233` as a leaf, 3 samples in run 1). `record` has 4 / 5 / 3 inclusive samples in the three runs.
- **H4 reading:** the 7.15 % pydantic `__init__` share is not event construction: its direct callers are `get_candidates` (`cooperation/providers.py:53`), `identity_resolver.resolve` (`:121`), `project_relation` (`relation.py:190`) and `filter_saliency`, i.e. H1/H2 territory, not engine-made events. Only 0.65 % is under the event path. A related observation, outside the H3/H4 rows: on `frontier_extended` the whole event subtree (frames in `event_shapers.py` or `event_recorder.py`) is 7.87 % (6.20 to 8.60), of which `event_shapers.py` is 3.74 % (2.41 to 4.84) and `extract_events` 3.10 %, with only 0.75 % pydantic `__init__`; the cost there is the shapers' own work, not validated construction.
- **Verdicts (threshold: median 2 % of the tick):** H3 **CLOSE** (0.69 %, whole range below 2 %). H4 **CLOSE** on `strategic_100` (shapers 1.18 %, event-path pydantic 0.65 %, whole range below 2 %). The `frontier_extended` shaper share (median 3.74 %, range straddling 2 %) is not an H4 `model_construct` target (the pydantic part is 0.75 %); rpg-planner decides whether the shapers themselves are worth a ticket.
- Limits: 535 to 661 kept samples per H3 run and 2452 to 2824 per H4 run, so a share under 1 % is a handful of samples (H3 `record` is 3 to 5 samples per run). Host and py-spy overhead as in section 8. Raw folded stacks: `reports/perf/tick_cost_remeasure/` (git-ignored).

**What is legitimate work and what budget it needs (input to the option (i) decision, not the decision).** Under the pinned contract on this loaded host the tick costs are idle_100 126 ms, movement_100 160 ms, mixed_200 233 ms, strategic_100 615 ms, corpus worlds 105 to 130 ms; the PROD profiles budget 50 to 100 ms per tick. Two projections, each from measured shares and an assumed saving (not a measurement after a fix): `strategic_100` (615 ms) would be about 615 x (1 - 0.59 x 0.7 - 0.30 x 0.5) = about 270 ms, where 0.59 is the share of the cooperation phase (H2, assumed 70 % saved) and 0.30 is the share of the hostility relation, H1 (about 32 % of the tick inclusive, assumed 50 % saved; H1 and H2 overlap a little, so this is an optimistic figure); H3 is about zero in `strategic_100`. The late corpus tick (130 ms) would be about 130 x (1 - 0.425) = about 75 ms, from H3 alone (42.5 % of the tick assumed removed): the legitimate work is well below the current tick, so a larger canonical budget for work that is mostly waste would price the waste in. These are projections from shares, not measurements after a fix.

### H5 attribution (`TCK-20261015-PERF-RESOLUTION-OVERHEAD-ATTRIBUTION`, 2026-10-16)
**Cause, proven by counterfactual, not by samples alone.** The folded stacks of five #597 profiles (`movement_1000` pinned and canonical, `strategic_100`, `idle_100`, `mixed_200`) replayed with the kernel's own timer accounting put 93 to 99 % of the residual on `pipeline.py:393` (`fused_strategic_pass`). A process-local timer wrapped around that call (no `src/` edit, wrapper inert: identical end-state fingerprints on the deterministic runs, 0.3 microseconds per tick) then measured, per tick and against the same run's `resolution_overhead`:

| scenario (contract, commit 9accca4ad) | `fused_strategic_pass` ms | `resolution_overhead` ms | residual |
|---|---|---|---|
| idle_100 pinned | 25.5 | 26.3 | 2.9 % |
| strategic_100 pinned | 55.2 | 60.2 | 8.3 % |
| movement_500 pinned / canonical | 125.2 / 248.0 | 127.6 / 249.7 | 1.9 % / 0.7 % |
| movement_1000 pinned / canonical | 345.0 / 564.2 | 348.7 / 567.8 | 1.1 % / 0.6 % |

**Ranked: (1) `fused_strategic_pass`, 92 to 99.4 % of the residual in every run; (2) everything else together (result sorting, update building, `refine` prologue and merges), 0.6 to 8 %.** Nothing else is large enough to name.

**The canonical jump at `movement_2000`** (`resolution_overhead` 40 % under canonical against 13 % pinned): in the `movement` runs the strategic pass costs 1.6 to 2.0 times as much under canonical, which is in SURVIVAL for every measured tick (248 against 125 ms at `movement_500`, 564 against 345 ms at `movement_1000`); it is not unattributed bookkeeping. **But the mode alone does not explain it:** on the corpus world `frontier_extended` (canonical, 1100 ticks crossing NORMAL, CONSTRAINED, DEGRADED and SURVIVAL, one process) the median wrapped strategic pass is flat across the modes, 12.7, 12.4, 13.1 and 13.0 ms, while the tick's wall time doubles (60 to 124 ms); the pass is 13.6 of 15.6 ms of `resolution_overhead` there (residual 12.9 %). So what makes the `movement` strategic pass costlier under canonical than pinned is **not established**: candidates (untested) are that the two contracts do not evolve the same world, or a property of the `movement` scenario. The growth of the tick in SURVIVAL on the corpus world is outside `fused_strategic_pass`. 15 to 20 measured ticks per `movement` run; `movement_2000` itself was not run.

**For rpg (through lead, the #593 hand-off):** fix the shadowed `t_start` (the timer fix above). The earlier suggestion to look at what `fused_strategic_pass` does differently under SURVIVAL is withdrawn: the corpus run does not show a mode effect in the pass.

## 4. The three held cost tickets, from the call-site evidence

* **`TCK-20260914-STATE-FINGERPRINT-COST-OBSERVED`**: `fingerprint` appears in **0.0 %** of the samples of every non-audit profile and in **3.5 %** under `audit_mode` (strategic_100). Recommendation: **update, not close**: not a material tick cost with replay off; the profiles run `no_replay`, so the `kernel.py:664` path under `replay_allowed` was untested here. **Updated 2026-10-18 (next paragraph): with replay on, the fingerprint is about 1 % but the phase-7 digest is 9 to 27 % of the tick; material, routed to PERF-M5-T04.**
  **Replay-on measurement (2026-10-18, PROVISIONAL: single host, `src/` not lifted; `profile_tick.py --replay`, `PROD_LARGE`, seed 42, 3 warmup + 30 measured ticks, a fresh process per run, 5 runs replay-off and 5 replay-on with `--sampler none`, median run, plus 1 py-spy run with replay on).** With replay allowed, the cost is the **phase-7 digest, not the fingerprint**: `kernel.py:1131` (`CanonicalHashScheduler().compute_digest`, `checkpoint.py:208`) is **9.2 %** of the tick-thread samples on `strategic_100` held in NORMAL (`--contract pinned`, a non-signal-contract supplement) and **27.1 %** on `corpus:frontier_extended` (canonical; NORMAL then CONSTRAINED, replay allowed on 30 of 30 ticks, richness FULL). The `REFINED_UPDATE` fingerprint at `kernel.py:664` is **1.0 % and 1.1 %**. The replay writer (`ReplayManager` emit, sink, buffer) has **no tick-thread samples** (it is not on the measured stack; no drops, `dropped_events_count` 0 in every run). Tick time, median of five runs, off to on: `strategic_100` pinned 512.6 to 568.9 ms (**+11.0 %**, middle-3 spread 5.7 % off and 12.2 % on); `frontier_extended` 104.8 to 129.9 ms (**+23.9 %**, spread 8.1 % off and **16.8 % on, above the 15 % rule: one run read 245.8 ms**, so read the share, not the percentage). `strategic_100` under the canonical contract leaves NORMAL (SURVIVAL on all ticks) and the governor **disallows replay on 30 of 30 ticks** (richness OFF): replay-on is then a no-op, and its +4.8 % (spread 2.9 % on, 7.9 % off) is the noise of the pair, not a cost. Read: fingerprint + digest are well above the ticket's 2 % line wherever replay is allowed, so the replay-on cost is **material**, but it is the digest, not `fingerprint()` (about 1 %): the ticket closes, and the digest goes to the PERF-M5-T04 Gate-A candidate (hierarchical/incremental hashing) as evidence only; nothing is fixed here. The digest share depends on whether production runs have replay allowed with richness FULL (NORMAL and CONSTRAINED do; SURVIVAL does not). Raw data: `reports/perf/fp_replay/` (git-ignored); table in the ticket's staging `evidence.md`.
  **Re-measure at `flat-sha256-v3` (2026-10-27, PROVISIONAL, `TCK-20261024-PROOF-DIGEST-HASHES-THE-CARRIED-STATE-IT-OMITS`; PERF-M5-T04 evidence):** same command shape on `corpus:frontier_extended` (canonical, `PROD_LARGE`, seed 42, 3 warmup + 30 ticks, replay on; every run NORMAL then CONSTRAINED, replay allowed 30 of 30 ticks at richness FULL, nothing shed), a v2 tree (`3533fde71`) against a v3 tree (`564b5bb57`) in one slot, 3 matched alternating pairs. **No increase in persistence-phase cost is detectable at n=3 matched pairs:** medians 41.8 against 41.8 ms per tick, 23.1 % against 23.7 % of the tick (ranges 32.7 to 43.7 ms at v2, 41.1 to 44.2 ms at v3); a difference smaller than about the v2 spread (about 10 ms) cannot be resolved. One py-spy run per arm read `compute_digest` at 13.7 % (v2) and 7.5 % (v3) of tick-thread samples; as single runs, the direction is treated as noise. This window does not reproduce the 27.1 % above (here 23.1 % phase-7 share, 13.7 % `compute_digest` at v2); the cause is not established (a different commit, after H1 and step B, and a different window). Gate: CPU idle >= 70 % and available memory >= 2.5 GB with loadavg1 logged and not gated (a deviation from the perf rule of loadavg1 < 1.5), and a first pass was excluded; the full table, gate readings and exclusions are in `agent-working/stored_artifacts/TCK-20261024-PROOF-DIGEST-HASHES-THE-CARRIED-STATE-IT-OMITS/evidence.md`. The same re-measure on `strategic_100` (`--contract pinned`, held in NORMAL, the shape of the 9.2 % above; 3 matched pairs, loadavg1 < 1.5 at every start) shows **no increase in persistence-phase cost detectable at n=3 matched pairs** either: persistence 54.7 against 54.5 ms per tick, 11.4 % against 10.5 % of the tick (v2 range 52.6 to 63.3 ms, v3 range 50.2 to 58.5 ms; a difference under about 11 ms cannot be resolved). One py-spy run per arm read `compute_digest` at 10.4 % (v2) and 28.7 % (v3); the v3 figure disagrees with its own phase timing (about 9 %) and had fewer samples, so it is treated as noise. Table in the same `evidence.md`, section 3b.
* **`TCK-20260914-DECISION-TRACE-WRITE-COST-OBSERVED`**: `decision_trace` frames are **0.0 to 1.4 %** of the tick-thread stacks (stacks are filtered to those containing the measured tick loop, so a writer thread's own frames are not counted). Recommendation: **close as not a tick cost** (perf-planner checks the close).
* **`TCK-20261006-COMBAT-ENGAGEMENT-HOSTILITY-PROJECTION-COST-STEP`**: **confirmed**, at 100 to 2000 entities, as H1; the fix stays with rpg Lane B; `combat_engagement` first appears between `c84352465` (none) and `132bf09ca` (2.2 s at 1000 entities, full tree) and stays at 2.2 to 3.5 s since.

## 5. Memory: the RSS "over the profile" is a harness artefact

T08 recorded `simq_corpus_frontier_extended` at 1703 MB and `frontier_marches` at 1568 MB on `PERF_512MB_LOCAL` (declares 512 MB). **Cause: `BenchHarness` runs the sampled ticks with `gc.disable()` (`bench_harness.py`, the `protocol.gc_disabled` field), and the engine produces cyclic garbage every tick.** Same world, same kernel, 100 ticks after 30 warmup ticks, tool `tracemalloc` and a gc on/off pair: gc **on** RSS 95 to 109 MB (+0.14 MB per tick, 86 ms/tick); gc **off** RSS 95 to 237 MB (+1.42 MB per tick, 101 ms/tick). 1.42 MB x 1100 ticks = about 1560 MB, the recorded `rss_delta` of 1587 MB. The profiled process without the harness stayed at 127 MB after 640 ticks. So the engine's working set is about 110 to 130 MB; **the 1.7 GB is garbage the collector was told not to collect**, and is not engine memory. (`tracemalloc` attributed only about 24 MB of Python allocations at the end; the rest of the growth is cycle garbage held by freed-but-uncollected containers and malloc arenas, so the gc experiment, not the allocation table, is the evidence. memray was not needed and not installed.) Nothing in `BenchHarness`, `compare()` or the governor under the canonical contract compares RSS with a profile's declared `ram_mb` (the memory guard exists only under LIVE). **Proposal (perf-owned, not built here, to be filed):** record `rss_high_water / ram_mb` in the benchmark record as a note (never a gate, OD-8), and either sample RSS after an explicit `gc.collect()` or stop disabling the collector for memory records, so a record's RSS describes the engine and not the harness. **Correction (`TCK-20261015-PERF-BENCH-RSS-AFTER-COLLECT-AND-DECLARED-MEMORY-NOTE`, 2026-10-16): the explanation stands, the "sample RSS after an explicit `gc.collect()`" proposal does not work.** A first after-collect reading on the 1100-tick `simq_corpus_frontier_extended` run stayed at 1702 MB, because the freed cyclic garbage's memory stays mapped in the allocator. 200-tick runs on the same world (same kernel call shape as the harness, `PERF_512MB_LOCAL`) separate the causes: collector off, RSS grows +285 MB (canonical) and +292 MB (pinned, NORMAL only) and is 402 MB after an end collect; collector on, +9 and +11.5 MB; no `BenchHarness` at all with the collector on, +3 MB; so the growth is the disabled collector, not the mode and not the harness's history list. `tracemalloc` saw a 324.6 MB Python peak during the window and 11.1 MB at its end (RSS minus traced: 431 MB): the garbage was freed and RSS did not fall. **`malloc_trim(0)` after the collect took RSS from 402 MB to 125.6 MB** (99.6 MB at the end of warm-up), which is the engine's working set. The benchmark record now carries `rss_after_trim_mb` for that reason (schema 1.2). **Follow-up (`TCK-20261016-PERF-BENCH-COLLECTOR-ON-MEMORY-PASS`, schema 1.3):** the record can now carry the engine working set itself, `working_set_mb`, read by a separate untimed collector-on pass in a fresh process (`rerun_baselines.py measure|record --memory-pass`, opt-in). One local run on `simq_corpus_frontier_extended` read 101.38 MB (delta +12.64 MB over the pass's warm-up), against the 311.6 MB `rss_after_trim_mb` and 1688.5 MB `rss_high_water` of the timed pass in the same record; one on `simq_corpus_frontier_marches` read 102.15 MB (delta +2.24 MB), against 272.51 and 1553.68 MB. Both worlds read about 101 to 102 MB, close to the 106.2 MB collector-on diagnostic, while the timed pass's own readings differ by world. The ledger rows have the full figures.

## 6. Then versus now (one run each, same runner, live contract, full trees, `movement` 1000, load 3.5 to 6)

| tree | mean tick ms | combat_engagement | resolution_overhead | cooperation |
|---|---|---|---|---|
| 2026-05-15 `20f773dee` | 333 | none (pre-hostility) | one `resolution` bucket 292 | none |
| `c84352465` | 1068 | none | 383 | 382 |
| `132bf09ca` | 5323 | 2174 | 2704 | 358 |
| 2026-10-06 `d135dd6be` | 6919 | 2227 | 3903 | 339 |
| 2026-10-14 `dc9b63c99` | 4452 | 3477 | 246 | n/r |
| today (this branch at `32242fdb7`, engine `src/` identical to main `2dabff8c1`) | 3880 | 2506 | 842 | n/r |

(n/r: not recorded; the cooperation phase was not among the top four phases of those two runs.)

`resolution_overhead` fell between October trees because DEV-017 stopped double counting the refine sub-phases, so totals before and after DEV-017 are not comparable; shares of the corrected accounting are. The first old-tree runs of this investigation used `src/` only and ran the engine's legacy content fallback; that reading ("5x growth since 2026-10-06") was withdrawn.

## 7. Ranked hand-off for rpg (#593)

1. **`EventRecorder.record` eviction** (`src/observability/event_recorder.py:209-222`): replace the per-event full scan with O(1) eviction. Largest single saving in long runs (35 to 40 % of the tick). Note that the all-CRITICAL branch (buffer full of CRITICAL events) also does `self.events.pop(0)`, which is O(n) on a list, so the O(1) design (per-severity deques or a ring buffer) must cover both paths.
2. **Hostility relation** (`faction.py` `is_hostile_compat`, `relation.py` `project_relation`, callers `combat_engagement/phase.py:310`, `engine/candidate_selector.py`, `engine/hostility.py`): memoise per faction pair per generation and gate by adjacency. Largest in dense and idle scenarios (30 to 60 % of the tick).
3. **Cooperation candidates** (`domains/cooperation/providers.py:53`, `entities/identity_resolver.py resolve`): per-tick index. 40 to 60 % of `strategic_100`.
4. **Event construction** (pydantic `__init__` in `observability/event_shapers.py`): skip validation for engine-made events. 5 to 10 %.
5. **Cycle garbage per tick** (about 1230 objects): find the reference cycles (events or closures) and break them.
6. perf-owned, not rpg: the declared-memory note and the gc-disabled RSS (section 5); a corpus-world profile with warmup of 600 ticks should be part of any future tick-cost baseline, because early ticks hide H3.

## 8. Limits of this evidence

One run per profile, a loaded host (load 1.2 to 6.4, other sessions' suites running), `py-spy` sampling (shares, not ms), 30 to 40 measured ticks (10 at 2000 entities), pinned fixes the mode only, `no_replay` profiles (replay-on costs are not measured), the movement 5000 point not run, `resolution_overhead` not broken down, old trees run under the live contract and compared by share. Re-measure on a quiet host before quoting a millisecond.

## 9. Stage 0 re-measure after H1 and H2 (`TCK-20261115-PER-PHASE-TICK-COST-AFTER-THE-HOSTILITY-AND-COOPERATION-FIXES`, 2026-11-16)

**Held fixed.** origin/main `db6b4579d` (contains H1 `35e80fb56` and H2 `dc059c49e`), run from the perf-planner worktree detached at that sha. `tools/perf/profile_tick.py --world <w> --seed 42 --profile PROD_SMALL --contract pinned --warmup 20 --ticks 200`; executor `ConcurrentExecutionAdapter`, 2 thread workers (the PROD_SMALL default); runtime mode NORMAL throughout. Python 3.13.7, ubuntu VM, 6 vCPU, each run `systemd-run --scope -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 4-5`, one at a time, quiet gate (`perf_baseline_policy.md` §2.2) passed before every run (load 0.06 to 0.82, MemAvailable 5188 to 5703 MB, CPUs 4 and 5 under 10 % busy, swap in+out 0 pages). Peak RSS 86 to 99 MB.

**Host limit.** The gate is not a strictly quiet host: idle Claude seat processes are not pinned off CPUs 4 and 5 (only `system.slice` is on 0 to 3) and run there at about 0.5 to 2 % each; swap held 3.9 of 8 GB. The ubuntu VM has also shown host-side vCPU stalls, which no guest gate sees. Not comparable with u24 figures: different host.

**Per phase**, median over 3 unprofiled (`--sampler none`) runs; range across the runs in brackets; share of the mean tick. Phases under 1 % are left out (they are in the run output).

| phase | `urban_political` ms | share | `crowded_frontier` ms | share |
|---|---|---|---|---|
| (tick) | 24.36 [23.75 to 25.34] | 100 % | 26.81 [26.23 to 28.31] | 100 % |
| resolution_overhead | 6.79 [6.46 to 7.08] | 27.9 % | 5.92 [5.80 to 6.15] | 22.1 % |
| advancement | 4.80 [4.67 to 4.97] | 19.7 % | 5.64 [5.50 to 5.96] | 21.0 % |
| combat_engagement | 3.92 [3.87 to 4.19] | 16.3 % | 4.09 [3.98 to 4.24] | 15.2 % |
| collection | 2.52 [2.48 to 2.53] | 10.4 % | 2.78 [2.74 to 3.08] | 10.4 % |
| locomotion | 1.79 [1.78 to 1.85] | 7.3 % | 2.63 [2.58 to 2.86] | 9.8 % |
| cooperation | 1.64 [1.63 to 1.68] | 6.7 % | 2.02 [2.02 to 2.17] | 7.7 % |
| governance_ecology | 0.43 | 1.8 % | 1.12 | 4.2 % |
| diplomatic_transitions | 0.44 | 1.9 % | 0.44 | 1.6 % |
| scheduling | 0.43 | 1.8 % | 0.40 | 1.5 % |
| economy | 0.39 | 1.5 % | 0.45 | 1.6 % |

Spread of the run means: `urban_political` 6.5 %, `crowded_frontier` 7.8 %.

**`frontier_living_world`: INCONCLUSIVE on this host.** Six timed runs, same spec, none voided: mean tick 57.55, 34.61, 42.65 ms (runs 1 to 3), then 39.75, 43.92, 37.16 ms (runs 4 to 6, re-run with lead-planner's go). Spread 54 % over runs 1 to 3, 17 % over runs 4 to 6, 56 % over all six. Run 1 is high in every phase, not one. Swap is ruled out for runs 4 to 6 (`pswpout` unchanged; `pswpin` +13, +4, +0 pages; `vmstat` si/so 0/0 before and after each run), and every gate read swap in+out 0. Cause not found; steal time was not recorded. Phase shares are stable across the runs (resolution_overhead 25.7 %, advancement 19.7 %, combat_engagement 16.4 %, collection 10.9 % at the median), but no millisecond figure is reported for this world.

**Resolution profile.** One `py-spy` run per world at 250 Hz (shares only; the sampler inflates ms). `fused_strategic_pass` (`src/engine/pipeline.py:394`) is not timed as its own sub-phase, so it sits in `resolution_overhead` (`kernel.py:441`, the Resolution total minus the recorded sub-phases). From the folded stacks:

| world | Resolution, % of tick | `fused_strategic_pass`, % of Resolution | % of tick | largest callee inside the pass |
|---|---|---|---|---|
| `frontier_living_world` | 73.9 % | 35.8 % | 26.4 % | `nearest_town_tile` 50 %, `evaluate_strategic_intent` 16 % |
| `urban_political` | 71.6 % | 32.4 % | 23.2 % | `nearest_town_tile` 50 %, `evaluate_strategic_intent` 17 % |
| `crowded_frontier` | 67.6 % | 28.6 % | 19.3 % | `nearest_town_tile` 31 %, `evaluate_strategic_intent` 23 % |

Cross-check: the pass's share of the tick (19 to 26 %) is close to `resolution_overhead`'s unprofiled share (22 to 28 %), as H5 found (section 3). Method: sampled stacks, no wrapper; `final_integrity` has its own timer on this tree (0.1 ms). `nearest_town_tile` inside the pass is the largest single item named here; that is a finding for rpg through lead-planner, not a fix.

**Limits.** 200 measured ticks after 20 warmup (early ticks; section 7 item 6 still applies to long runs), one seed, PROD_SMALL with the concurrent executor only, one py-spy run per world, `frontier_living_world` unresolved, the host limit above.

## 10. Profile of main `99a83adc9` (`TCK-20261118-PROFILE-MAIN-99A83ADC9-RESOLUTION-OVERHEAD-AND-WALL-CLOCK-PER-1000-TICKS`, 2026-11-18)

**PROVISIONAL, measurement only, no `src/` change.** Tree: `99a83adc9` merged into the perf-planner branch (the branch adds only docs and tickets). Runs: `profile_tick.py --seed 42 --contract pinned`, one at a time under `systemd-run --scope -p MemoryMax=1G -p MemorySwapMax=0 taskset -c 2-3` (CPUs 2-3 because the births lanes use 4-5). Corpus worlds: `--profile PROD_SMALL --warmup 20 --ticks 200`. Synthetic: `--profile PROD_LARGE --warmup 5 --ticks 30`. Python 3.13.7, ubuntu VM, 6 vCPU.

**Host limit: every figure here is from a loaded host.** A births pytest ran throughout (load 1.0 to 1.9, MemAvailable 5.0 GB), against load 0.06 to 0.82 in section 9. Swap-out was logged per run; a run with `so` above 100 pages/s is marked N. Idle seats are not fenced off the CPUs (TCK-20261116-TIMING-RUNS-SHARE-THEIR-CPUS-WITH-IDLE-SEATS), the steal counter read 0 on every run (it cannot see host-side stalls). No figure below is a quiet-host number.

**Correction 2026-11-29 (swap labels and unit in section 10).** Two things are wrong in the swap readings below. No figure is changed.

1. **Unit.** Every "pages/s" is the `so` column of `vmstat` with no unit option, which is **KiB/s**. The "100 pages/s" line was in effect a 100 KiB/s line, and "118 pages/s (about 236 pages)" is 118 KiB/s (about 236 KiB).
2. **Zeros.** The per-run maximum was taken by a faulty command. `vmstat` repeats its header about every 22 samples (about 44 s at `vmstat 2`), and after the first repeat the command printed 0 whatever the later rows held. A non-zero value, or a zero from a run that ended before the repeat, can be right; a zero from a longer run shows nothing. The raw files are gone. The header position is inferred from later logs on the same host. The table in 10.5 shows the effect: its four rows of 38.4 s of ticks or less read 51 (consistent with the since-boot line of `vmstat` being included), and its four of 44.1 s or more read 0.

| reading | standing |
|---|---|
| quiet-gate "swap-out 0" and the `pswpout` counter readings (section 9) | not affected (`/proc/vmstat` counters) |
| 10.1 values 1942, 306, 1830 and "none"; the "4 of 21 R1 to R3 runs" count; 10.4, including 32034 | stand, in KiB/s (short runs; the R1 script was not tied to its table) |
| 10.1b, 200-tick runs; the urban and crowded 1000-tick runs | stand |
| 10.1b, `frontier_living_world` 1000-tick runs | not confirmed (32 to 34 s of ticks plus start-up; wall time not kept) |
| 10.5 rows reading 51 | no sample above 51; the run's own maximum is not known |
| 10.5 rows reading 0 (`frontier_extended`, `mixed` 100, 200, 400) | label not established |
| 10.5b `urban_political` 118 and `crowded_frontier` 0 | stand |
| 10.5b `frontier_living_world`, `frontier_extended`, `simq_scale_stress_seed42` 0 | not confirmed (32 to 35 s of ticks plus start-up) |
| 10.5b `mixed` 100, 200, 400 0 | label not established |
| 10.8 py-spy at `mixed` 400 (476 s), "swap-out 0" | label not established |

Where a label is not established, the values beside it are unchanged and the absence of swapping is not re-established. The steal readings do not come from this command.

### 10.1 Per-phase ms (R1: 3 runs per gate world, unprofiled)

| world | mean tick, runs 1/2/3 (ms) | spread | noisy runs (swap) | resolution_overhead | advancement | combat_engagement |
|---|---|---|---|---|---|---|
| `frontier_living_world` | 48.2 / 44.2 / 49.9 | 13 % | 2 and 3 (so 1942, 306) | 14.5 ms | 8.8 ms | 7.7 ms |
| `urban_political` | 28.1 / 22.1 / 24.5 | 24 % | none | 6.5 ms | 4.7 ms | 4.2 ms |
| `crowded_frontier` | 31.7 / 35.1 / 32.4 | 10 % | 1 (so 1830) | 7.2 ms | 6.8 ms | 5.3 ms |

Phase figures are medians of the three runs. All three worlds exceed the 10 % noisy line or sit on it, so **the tick figures are NOISY**, and `crowded_frontier` and `frontier_living_world` read 18 to 28 % above section 9 (26.8 ms; 39 to 58 ms) with the same code in the hot phases. Treat the shares, not the ms, as the result. A quiet-host rerun is owed.

#### 10.1b Rerun of R1 on loaded host, pinned cpus 4-5, steal/swap recorded (2026-11-19, tree `99a83adc9`, `src/` unchanged, PROVISIONAL)

Same three worlds, seed 42, `PROD_SMALL`, `--contract pinned`, `--sampler none`, `taskset -c 4-5`, `MemoryMax=1G`, `MemorySwapMax=0`, quiet gate before each run (cpus 4-5 under 10 % busy, swap-out 0). About 16 seats were up, so this is **not** a quiet-host reading. CPU steal was 0 jiffies on cpus 4 and 5 and real swap-out was 0 in all 18 runs. Raw data: `/data/vboxuser/perf_runs/r6` (1000 ticks) and `r6b` (200 ticks).

| world | R1 original, 200 ticks, cpus 2-3 (median ms, spread) | rerun 200 ticks (runs 1/2/3 ms, spread) | rerun 1000 ticks (runs 1/2/3 ms, spread) |
|---|---|---|---|
| `frontier_living_world` | 48.2, 13 % | 31.1 / 31.4 / 31.0, 1.2 % | 33.6 / 32.0 / 32.0, 5.1 % |
| `urban_political` | 24.5, 24 % | 19.0 / 19.3 / 18.7, 3.4 % | 20.2 / 18.8 / 19.5, 7.2 % |
| `crowded_frontier` | 32.4, 10 % | 21.6 / 21.7 / 21.9, 1.3 % | 19.3 / 18.6 / 18.9, 3.5 % |

Reading: with the timed run pinned to cpus 4-5 and steal and swap at 0, every spread is 1.2 to 7.2 % against 10 to 24 % in the original R1, and the means are 20 to 35 % lower. Frontier gives its first reading under the 10 % line (section 9 called it INCONCLUSIVE). The 200-tick and 1000-tick sets are not interchangeable (`crowded_frontier` is 21.7 ms at 200 ticks and 18.9 ms at 1000), so they are kept apart. The phase shares in 10.1 are unchanged by this rerun. The original R1 was taken on cpus 2-3 with a births pytest running, which fits its NOISY label; this is evidence for the timing-host choice, not a baseline (`perf_baseline_policy.md` section 2.2 still asks for a quiet host).

### 10.2 resolution_overhead, broken down (R2: one py-spy run per world, 250 Hz; shares of all samples, 779 / 1444 / 912 samples, so about ±1 point)

`resolution_overhead` (`kernel.py:441`) is Resolution minus the sub-phases the pipeline timed itself. The untimed `run_phase` children of `_phase_resolution` are:

| untimed child (`pipeline.py` line) | urban | frontier_living | crowded |
|---|---|---|---|
| `strategic_intelligence` = `fused_strategic_pass` (:394) | 28.4 % | 28.5 % | 21.1 % |
| `movement_routing` (:301) | 2.7 % | 5.5 % | 5.6 % |
| `action_routing` (:299) | 2.1 % | 2.6 % | 2.5 % |
| `compute_common_enemy_pairs` (:268) | 2.4 % | 1.8 % | 2.5 % |
| `groups` (:412) | 1.9 % | 1.6 % | 1.2 % |
| `world_dynamics` (:344) | n/a | 5.7 % | 5.0 % |

`resolution_overhead` itself was 26 % / 29 % / 22 % of the tick unprofiled, so the pass is of the same size as the overhead (py-spy shares run a little above the unprofiled ones), as H5 found. Not one of the others is above 6 %. The unnamed remainder is under 10 % of `resolution_overhead`. `combat_engagement` (:322, 15 to 17 %) and `cooperation` (:219, 6 to 8 %) are timed sub-phases and are not part of the overhead.

Inside `fused_strategic_pass`:

| callee | urban | frontier_living | crowded |
|---|---|---|---|
| `nearest_town_tile` (`town_targeting.py:16`; of which the key `lambda` at :18) | 15.9 % (10.1 %) | 17.6 % (11.9 %) | 8.2 % (4.8 %) |
| `evaluate_strategic_intent_with_expiry` (`intelligence.py:1282`) | 3.9 % | 3.7 % | 3.3 % |
| `enforce_bandwidth` (`detour.py:212, 247`) | 1.2 % | 1.3 % | 2.6 % |
| `infer_blockers` (`intelligence.py:258`) | 1.2 % | 0.4 % | n/a |
| pass self time | 2.4 % | 1.8 % | 1.9 % |

`nearest_town_tile` is 39 to 62 % of the pass. It is a `min()` over every town tile, run once per entity (callers: `intelligence.py:397, :674`, `redirection.py:138`), with a Python key lambda; town tiles do not move within a tick.

### 10.3 H1, H2, H3 on `99a83adc9`

| item | share now (urban / frontier_living / crowded) | before | verdict |
|---|---|---|---|
| H1 `is_hostile_compat` (stacks containing it) | 3.2 % / 3.0 % / 3.4 % | 10 to 28 % | **reduced to about 3 %** (not zero) |
| H2 `cooperation get_candidates` | 3.0 % / 2.3 % / 2.3 % | 10 to 61 % | **reduced to 2 to 3 %** |
| H3 `EventRecorder.record` (`event_recorder.py` frames) | 1.0 % / 0.7 % / 0.5 % | 42.5 % (Oct), 0.69 % (10-22) | **gone** (about 1 %) |

Shares are the fraction of all samples whose stack contains the function (each sample counted once), one py-spy run per world, about 1 point of noise.

### 10.4 Synthetic scenarios (R3, 2 runs each, 30 ticks after 5 warmup, `PROD_LARGE`)

| scenario | mean tick ms (run 1 / 2) | section 2 (Oct) | top phases (run 1) | note |
|---|---|---|---|---|
| `idle_100` | 70 / 61 | 126 | combat_engagement 37 %, resolution_overhead 28 % | |
| `combat_10` (`--entities 20`) | 44 / 39 | 51 | cooperation 24 %, combat_engagement 23 % | |
| `mixed_200` | 104 / 137 | 233 | combat_engagement 28 %, resolution_overhead 20 % | spread 31 %, NOISY |
| `strategic_100` | 201 / 171 | 615 | cooperation 41 %, resolution_overhead 20 % | spread 15 %, NOISY |
| `movement_100` | 48 / 59 | 160 | combat_engagement 36 %, resolution_overhead 27 % | spread 20 %, NOISY |
| `movement_500` | 654 / 731 | 1611 | combat_engagement 60 %, advancement 13 % | run 2 swapped (so 32034), NOISY |

Every scenario is 2 to 3.5 times cheaper than in October (the Oct figures are on a different host and venv: indicative only). `combat_engagement` still grows with the population (36 % at 100 entities, 60 % at 500).

### 10.5 Seconds per 1000 ticks and peak RSS by entity count (R4: 1000 ticks after 20 warmup, one run each, all 8 records complete)

**Correction.** The corpus worlds do not have 200 entities. `profile_tick.py --world` ignores `--entities`, and the `entities: 200` line in its `phases.md` header is the unused default. The compiled counts (`world_compile_report.json`) are 55 (`frontier_living_world`), 30 (`urban_political`), 38 (`crowded_frontier`), 65 (`frontier_extended`), 74 (`simq_scale_stress_seed42`). Population at tick 1000 is not recorded by the tool, so the table gives the compiled count. A corpus world cannot be scaled up by this tool (and new tooling is paused), so entity scaling comes from the synthetic `mixed` scenario at 100, 200 and 400 entities, plus the two larger corpus worlds.

| run | entities at start | s per 1000 ticks (mean tick ms) | p95 ms | peak RSS MB | top phases | swap `so` max | status |
|---|---|---|---|---|---|---|---|
| `urban_political` | 30 | 23.0 | 33.0 | 98.0 | resolution_overhead 31 %, advancement 18 %, combat_engagement 14 % | 51 | |
| `crowded_frontier` | 38 | 21.8 | 32.7 | 104.1 | resolution_overhead 24 %, advancement 22 %, combat 14 % | 51 | |
| `frontier_living_world` | 55 | 38.4 | 54.1 | 112.4 | resolution_overhead 27 %, advancement 18 %, combat 14 % | 51 | |
| `frontier_extended` | 65 | 44.1 | 60.3 | 131.7 | resolution_overhead 27 %, advancement 19 %, combat 14 % | 0 | |
| `simq_scale_stress_seed42` | 74 | 36.2 | 55.5 | 128.1 | resolution_overhead 23 %, advancement 22 %, combat 13 % | 51 | |
| `mixed` PROD_LARGE | 100 | 66.1 | 120.4 | 107.9 | cooperation 25 %, resolution_overhead 20 % | 0 | |
| `mixed` PROD_LARGE | 200 | 206.9 | 463.1 | 141.1 | cooperation 31 %, combat 19 %, resolution_overhead 18 % | 0 | |
| `mixed` PROD_LARGE | 400 | 563.7 | 1098.3 | 220.2 | cooperation 37 %, combat 19 %, resolution_overhead 16 % | 0 | |

(`so` is the highest vmstat swap-out in pages/s during the run; none is above the 100 pages/s line, so no R4 run is marked N for swap.) All eight ran on a host with a births pytest up (load 1.7 to 2.3) and a births heavy process was seen at the `mixed_200` gate (the script waited until it ended); the mean ticks are still **NOISY** until a quiet-host rerun.

Correction 2026-11-29: the unit is KiB/s, and the zeros of the runs from 44.1 s up are not established (see the correction at the top of section 10).

What the table says:
- **Corpus worlds: no growth with run length.** The 1000-tick means (22 to 44 ms) are at or below the 200-tick means of section 10.1 (22 to 50 ms) for the same worlds; the cost follows the entity count (55 to 74 entities: 36 to 44 ms), not the tick number.
- **`mixed` scales faster than linear but not quadratic.** 100 to 200 entities: tick x3.1 (exponent 1.65); 200 to 400: x2.7 (exponent 1.45). Peak RSS grows slowly: 108, 141, 220 MB, about 0.3 to 0.4 MB per entity, so memory is not the constraint at these sizes.
- **Long runs are heavier than short ones in `mixed`.** `mixed_200` is 207 ms over 1000 ticks against 104 to 137 ms over 30 ticks in section 10.4, and its p95 (463 ms) is 2.2 times its mean: the tick cost grows during the run and is bursty.
- **`nearby_entities` at 400 to 500 entities is not yet attributed.** R4 ran unsampled; `combat_engagement` stays at 19 % of the `mixed` tick up to 400 entities, `cooperation` takes the largest and growing share (25, 31, 37 %). A py-spy run at `mixed` 400 is owed (births slot).

**Wall clock per fantasy year (rpg-designer's horizon check, recomputed here).** The year is 120 days: `TICKS_PER_DAY` 2400 x `DAYS_PER_SEASON` 30 x `SEASONS_PER_YEAR` 4 = 288,000 ticks (`src/core/calendar.py:10-13`, the 2026-08-29 calendar decision); `max_age` is 70 fantasy years (`state.py:168`), adulthood 12 (`cohort.py:19`). With a 365-day year every figure below would be 3 times larger; it is not.

| population | s per tick | wall clock per fantasy year | wall clock for 70 years |
|---|---|---|---|
| `frontier_living_world`, 55 bodies, fixed (38.4 s per 1000 ticks) | 0.0384 | 3.07 h | 8.97 days |
| 200 bodies, cost x6.5 to x8.5 (exponent 1.45 to 1.65 from 55) | 0.25 to 0.33 | 20 to 26 h | 58 to 76 days |
| 400 bodies, cost x18 to x27 (same exponents) | 0.69 to 1.02 | 55 to 82 h | 160 to 240 days (5.3 to 7.7 months) |
| 400 bodies from the synthetic absolute figure (`mixed_400`, 563.7 ms, x14.7) | 0.56 | 45 h | 132 days (4.3 months) |

Caveats: each figure comes from one noisy run on a loaded host; the exponents are measured on `mixed` (100 to 400 entities), not on a corpus world, and the synthetic world is not like for like with the corpus; the population is assumed fixed at each row, and births will move it. Treat the table as an order of magnitude, not a forecast.

**Temporal scale is not execution cost.** The owner keeps temporal scaling (ticks per progression; audit #715 6967725212) separate from execution performance (cost per tick, semantics kept). A 13 to 29 % cut of the tick (10.6) does not change the generation horizon: it makes each tick cheaper, not each simulated span longer.

#### 10.5b Rerun of R4 on loaded host, pinned cpus 4-5, steal/swap recorded (2026-11-19, tree `99a83adc9`, one run each, 1000 ticks after 20 warmup, `/data/vboxuser/perf_runs/r7`)

Same gates and settings as 10.1b. Steal 0 jiffies on cpus 4 and 5 in all 8 runs. `urban_political` is **swap-touched**: one 2-second vmstat interval showed swap-out 118 pages/s (about 236 pages) near the end of the run, over the 100 pages/s mark. The other seven runs show 0. Likely cause, unverified: the kernel paging out an idle seat (the guest had 3.0 of 8 GB swap in use), since the timed process has `MemorySwapMax=0`. Its tick (19.8 ms) matches the 10.1b urban reads (18.8 to 20.2 ms).

Correction 2026-11-29: the unit is KiB/s; "the other seven runs show 0" is not established for `mixed` 100, 200 and 400 and not confirmed for three others (see the correction at the top of section 10).

| run | mean tick ms (original R4) | p95 ms | peak RSS MB | change from original |
|---|---|---|---|---|
| `urban_political` (swap-touched) | 19.8 (23.0) | 28.0 | 97.6 | -14 % |
| `crowded_frontier` | 18.5 (21.8) | 26.3 | 103.9 | -15 % |
| `frontier_living_world` | 32.3 (38.4) | 42.4 | 111.1 | -16 % |
| `frontier_extended` | 35.1 (44.1) | 45.5 | 131.5 | -20 % |
| `simq_scale_stress_seed42` | 32.3 (36.2) | 44.3 | 127.8 | -11 % |
| `mixed` 100 | 53.9 (66.1) | 97.4 | 106.5 | -18 % |
| `mixed` 200 | 148.3 (206.9) | 296.5 | 140.7 | -28 % |
| `mixed` 400 | 443.7 (563.7) | 792.4 | 220.3 | -21 % |

Seconds per 1000 ticks are the mean tick in ms (for example `frontier_living_world` 32.3 s). The wall-clock-per-fantasy-year table above still uses the original R4 figures; scaling it by these rerun figures would shorten each row by the same percentages and is left as a later step, since this is one run per row.

### 10.6 Ranked fix list (each goes back as its own ticket, `src/` via rpg-planner; savings are shares of the tick, from this section)

| rank | fix | evidence | waste or legitimate | expected saving | determinism |
|---|---|---|---|---|---|
| 1 | **`nearest_town_tile`**: answer the nearest-town-tile query from a per-tick structure (grid or sorted tiles, built once per tick from `state.town_tiles`) instead of a `min()` with a Python lambda per entity | 8 to 18 % of the tick (10.2) | waste: same static tiles scanned per entity | **6 to 15 % of the tick**, say 8 to 15 % after the build cost | none if the tie-break `(distance, x, y)` is kept; add a parity test against the current function |
| 2 | **`dataclasses.replace` and the apply path**: `apply_generation` > `build_plan` > `_compute_entity_changes` is 9 to 12 % of the tick, and replace/`_replace` leaf frames total 16 to 17 % (apply.py:14, 18 and the strategic pass) | 10.2 and the folded stacks | likely partly waste (copying whole records per change) | **4 to 8 % of the tick** if the copy is narrowed; needs a call-site count before a ticket | none if the committed value is unchanged |
| 3 | **`nearby_entities`** (`spatial_query.py:59, 60`): the neighbourhood query is 4 to 6 % self time at corpus size and drives `combat_engagement` growth at 500+ | 10.2, 10.4 | legitimate neighbourhood, quadratic without a spatial index (H6) | 3 to 6 % of corpus ticks; the large share is at 500+ entities (combat 60 %) | none |
| 4 | **`evaluate_strategic_intent_with_expiry`** (3 to 4 %) and **`enforce_bandwidth`** (1 to 3 %) | 10.2 | unknown; the pass must evaluate each entity | 1 to 3 % | none |
| 5 | **`movement_routing` / `world_dynamics`** (5 to 6 % each in two worlds) | 10.2 | not looked into | not estimated | none |

None of them touches the per-tick commit sort (`kernel.py:593`) or exact replay. Items 1 to 3 together are 13 to 29 % of the tick, so the corpus worlds could drop from about 25 to 33 ms to about 20 to 26 ms. Item 1 was already handed to rpg via lead after section 9.

### 10.7 Apply path audit (read-only; `apply_generation` > `build_plan` > `_compute_entity_changes`)

- `apply_generation` is 10 to 13 % of the tick (section 10.2 stacks), nearly all of it in `build_plan` (`apply_plan.py:386`) > `_compute_entity_changes` (`apply.py:103`).
- The local `replace` (`apply.py:8-27`) is 5.8 % (`urban_political`) and 6.8 % (`crowded_frontier`) of the tick, inclusive. It is a Python loop over every dataclass field per call, and each pass tests `"CLASSVAR" in str(field_def._field_type).upper()` per field, a string build that does not depend on the call. Call sites inside `_compute_entity_changes`: `apply.py:158, 190, 195, 223, 239` (0.5 to 1.0 % each), plus `patches.py:254, 539`.
- `dataclasses._replace` frames elsewhere (strategic pass, 1 to 3 %) add to the 16 to 17 % replace-ish leaf total.
- Not yet measured: calls per tick and fields per call, so the saving is not yet sized below "4 to 8 % of the tick"; the ticket for it starts with a call-site count. Sequencing (rpg-planner via lead): after M1 Phase 1.

### 10.8 Runs added on 2026-11-19, and what is still owed

- Done: the reruns of R1 and R4 (10.1b, 10.5b) and the py-spy runs below. All are on loaded host, pinned cpus 4-5, steal/swap recorded; none is a quiet-host baseline.
- **py-spy at `mixed` 400 (before-profile for rpg-planner's SOLO cooperation ticket).** Tree `c505357b3` (origin/main), `PROD_LARGE`, seed 42, `--contract pinned`, warmup 20, 1000 ticks, 250 Hz, cpus 4-5, `MemoryMax=1G`; wall 476 s, peak RSS 224.5 MB, steal 0, swap-out 0; data `/data/vboxuser/perf_runs/r5/mixed_400_pyspy`. Mean tick 467.7 ms (py-spy inflates it; read shares). `cooperation` is 35.0 % of the tick and 33.7 % of all samples sit under `CooperationPhase.execute`: **about 23 % at `get_candidates` (`cooperation/providers.py:111`)**, 3.4 % at `:148`, every other callee under 1 %. The after run must use the same command, seed and host conditions (tree: the SOLO branch's base).

  Correction 2026-11-29: "swap-out 0" for this 476 s run is not established (see the correction at the top of section 10).

- **`providers.py:111` is also one of the 13 direct faction-hostility sites** that the why-it-fights code step moves into one extracted module. Whoever changes that line should read both tickets (SOLO cooperation and why-it-fights).
- py-spy on the 3 gate worlds (`c505357b3`, 200 ticks, `/data/vboxuser/perf_runs/r5/*_pyspy`): cooperation 6.5 % (`urban_political`), 5.7 % (`crowded_frontier`), 8.6 % (`frontier_living_world`); combat_engagement 16.1 to 16.3 %; resolution_overhead 29.2, 22.9, 26.6 %. These are the SOLO ticket's before-profile for the gate worlds.
- Still owed: a quiet-host reading (needs the timing-host choice in `TCK-20261116-TIMING-RUNS-SHARE-THEIR-CPUS-WITH-IDLE-SEATS`), and the same profiles at 500 entities.

### 10.9 Limits

One py-spy run per world (779 to 1444 samples, ±1 point); corpus worlds at their compiled size of 30 to 74 entities (not 200); R1 and R2 at 200 ticks after 20 warmup, R4 at 1000 ticks, one run each; two runs for synthetic in R3; loaded host with swap activity in 4 of 21 R1 to R3 runs; reruns of R1 and R4 exist only on a loaded host, pinned cpus 4-5, steal/swap recorded (not quiet-host); no py-spy run at 400 or 500 entities yet; `advancement` (20 % of the tick) is attributed only to `apply_generation` (about 10 to 13 %) and `_phase_observability` (about 7 %), no deeper.
