---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261222-SHARED-WEEKLY-MONITORING-FILES-CONFLICT-OPEN-PRS
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# Plan
1. Writers: target name from `monitoring_batch_identifier.resolve_write_target(kind, week, cwd=<tree written into>)`; a caller's `data_dir` keeps its base and takes that file name. Rows, fail-open handling and the guard's decisions are untouched.
2. Readers: a single `monitoring_shard_paths.week_kind_paths(week_dir, kind)` (bare file first, then shards), used by `load_family`, `_reset_declarations`, `reset_boundary.read_rows`.
3. `week_close`: add the five to `CLOSE_KINDS`; the main-checkout sweep takes `<kind>.jsonl` and `main.<kind>.jsonl`. `week_close_nudge`: count the five.
4. `settings_freshness`: count the five shard names and all five bare names.
5. Docs: `docs/agent-monitoring/README.md` and `schema.md`.
6. Time the guard and the prompt hook on a writing call before and after.
