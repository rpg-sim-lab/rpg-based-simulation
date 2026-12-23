---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD
artifact_type: investigation
tags: [process-improvement, agent-monitoring]
---

# Investigation

Code read (writer, store, week close, compare), a read-only reader inventory by a subagent, and one run of
`monitoring_store_compare.py`. No tests run.

## Parallel run so far (u24, `--since 2026-12-22T14:57:00Z`, run 12-23 from the seat worktree)
| kind | store | git | store_only | git_only |
|---|---|---|---|---|
| tools | 1890 | 4052 | 0 | 2162 |
| manual_actions | 14 | 26 | 0 | 12 |
| context_over | 15 | 27 | 0 | 12 |
| precompact | 0 | 7 | 0 | 7 |
| reset_boundary | 14 | 51 | 0 | 37 |
| role_boundary | 1 | 2 | 0 | 1 |
| governing_edits | 12 | 27 | 0 | 15 |

- Nothing is in the store only. 13 files (192 rows) are Ubuntu's, listed apart. Store: 29 files, 0.67 MB.
- 22 local worktrees have no `monitoring_store.py`, so they write git only. This probably explains `git_only`, but it
  is **not proven file by file**; AC1 needs that before the switch (map each differing batch to its worktree and the
  time it first had 8858107a3). The seat worktree got the code on 12-23.
- Ubuntu's compare output: not recorded here.

## Readers of the moved kinds (none reads the store today, except compare)
- At a live session or ticket close, wrong without this week's rows: `record_events.compute_tool_stats` (also hand
  closures), `hand_closure_time.resolve`, `shadow_reviewer_events`, `reset_boundary.read_rows` (SessionStart),
  `verify_referential_integrity`, `manual_actions.load_refusals`.
- Week close: `_fold_kind`, the main-checkout sweep, `rederive_week_durations`, `week_close_nudge`.
- Reports: `generate_retro` (+ `session_layer_report`), `build_index`/`validate`, `tool_call_count_mismatch_check`,
  `monitoring_anomaly_validator`, `sidecar_attribution_coverage_check`, `duckdb_view`, `manifest`,
  `weight_sensitivity_check`, `read_ranged_baseline`, `agent_tool_usage_baseline`, `skill_usage_metric`,
  `retrieval_baseline_metrics`, `bash_command_mix` and `delivery_cost_measurement` (tree mode).
- Git-ref modes, `main_integrity_report`, `src/api/agent_ops_dashboard/ingest.py`, `agent_replay*`: not changed.

## Facts that shape the design
- Every writer goes through `writer.py`; only the week close writes these files directly.
- In `both` mode a row is in git and in the store mirror, byte-identical. Folding the mirror would double it.
- The week close drops exact-duplicate lines; git moved-kind files hold 94 extra exact copies today (tools 83).
- `writer.py` already falls back to git if the store module fails to import.
- `settings_freshness._APPEND_ONLY_KINDS` omits `precompact` (existing gap, not from this ticket).
