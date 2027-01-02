---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261019-D80B-ENGINE-STOPS-IMPORTING-SIMQ-POST-APPLY-OBSERVER-HOOK
artifact_type: investigation
date: 2027-01-01
tags: [observability]
---

# Investigation

Read on main 6055b3fda. Nothing was run.

## What the kernel does today
- `Kernel.__init__` calls `build_quality_wiring` when observability is not OFF, gives `hub.on_envelope` to `EventRecorder.for_run(quality_fn=...)`, then starts the feed.
- `Kernel.shutdown` stops the feed, shuts the recorder down (worker joined, last drain done), then writes the quality report and closes the persistence.
- `Kernel.quality_hub` has one reader in `src/`: `src/api/server.py`. `event_extractor.py`, `extraction/quests.py` and `tools/entity_lifecycle_score.py` only name the module `quality_hub.py` (two comments, one import of `QualityHub`); they do not read the property and need no change.
- The import is the one SimQ line in `import_layers_baseline.txt`, repeated in `importlinter.toml`.

## The feed does nothing inside the kernel
`InProcessQualityFeed` stores the hub for `health()`, which nobody calls through the kernel. In broker mode the hub is None, so `start` is never called and `stop` has nothing to stop. Only the error for an unknown `QUALITY_FEED_MODE`, raised while the kernel is built, can be seen from outside. It must stay.

## Who reads the scores that a kernel writes
Only the API (quality pages and the report at the end). `calibrate_simq.py`, the SimQ nightly and `simq_long_run_observation.py` replay `simulation_events.jsonl` through a hub of their own. No gate, nightly batch or daily report file opens `quality_scores.jsonl` or `quality_report.json` of a run directory (searched by name; testing-planner found the same).

## Construction sites
See the table in plan.md. `tools/test_architecture/rpg_gate_run.py` is one of the files `harness_hash` covers, so any edit there makes every gate baseline stale.

## Why this ticket ships alone
- D80C (offline reader) edits the calibration tools and run health, not the kernel.
- The redelivery ticket edits the hub's entry. Its first step is a measurement.
- The scenario-restore ticket is about class-level ledgers that `reset_run_state` clears. Explicit observers do not change them.
- RunLedger does not fit this hook: it reads (prior state, current state, update) and returns events that go into the stream. This hook only receives finished envelopes. Joining them would need a second kind of hook with one user. RunLedger is already outside the engine.
- D80C and later observers build on this one, and groundwork ships alone (rpg-private#2 8274372529).

## Stale parts of the ticket
- Line numbers: now about 255-271, 318-323, 1131-1157 of `kernel.py`.
- Baseline v1 is not comparable with today's main. rpg-planner accepted the proof in test_plan.md instead (2027-01-01) and counts memo row 82's paired numbers as met by it.
