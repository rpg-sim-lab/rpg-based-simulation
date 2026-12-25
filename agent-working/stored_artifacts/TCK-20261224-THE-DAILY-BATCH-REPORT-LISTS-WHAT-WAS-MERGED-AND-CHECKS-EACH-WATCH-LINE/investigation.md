---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-THE-DAILY-BATCH-REPORT-LISTS-WHAT-WAS-MERGED-AND-CHECKS-EACH-WATCH-LINE
phase: open
date: 2026-12-24
tags: [testing]
---

# Investigation

- The metric step reads `simulation_events.jsonl`; `EventRecorder.record` sheds INFO events under queue pressure and `try_push` can refuse.
- `event_count_by_type` is incremented before either, and `shutdown` does not clear it (`clear` does).
- There is no registry of event names; names are string constants across `src/`.
- `merge_range` (SimQ nightly) walks first-parent merges with a fixed scope.
- The report job checked out one commit; the walk needs `fetch-depth: 0`.
