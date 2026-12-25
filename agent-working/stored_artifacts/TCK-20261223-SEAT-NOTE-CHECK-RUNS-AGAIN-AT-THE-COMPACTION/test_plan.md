---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION
artifact_type: test_plan
phase: done
date: 2026-12-25
tags: [process-improvement, agent-monitoring]
---

# Test plan: the note check runs again at the compaction

In `tests/tools/test_session_start_compact.py` unless named. Real git repo and transcript in `tmp_path`, light runner.

1. Current at `PreCompact`, then a commit more than 10 minutes newer than the note: the SessionStart line names "older than your last commit or dispatch". Rows: `before` current, `after` stale.
2. The same with a sent dispatch, followed by a compaction boundary row in the same transcript.
3. Current both times: no line; two rows, both current.
4. Idle seat: stale at both checks with nothing in between gives the same state and reasons twice, and one line. A missing note gives `missing` and the line.
5. A seat outside `COMPACTION_PILOT_SEATS`: the present tests, moved to such a seat, pass with their text unchanged, and no row is written.
6. `startup`, `resume`, `clear` for a listed seat: no line, no row.
7. The check raises: no line, row `unknown`. A failed row write: the line is still printed.
8. The check raises inside the full `build_context` for a listed seat: the card and the handover note are still in the output.
9. Tail: a dispatch 3 MiB before the end of the transcript is found (fails with the 2 MiB tail).
10. `tests/tools/test_monitoring_store_only.py`: the after-row reaches the host store and no shard.
11. `tests/tools/test_context_pilot_report.py`: one compaction with both rows is counted once per `check`; a row without the field counts as `before`.

Also run: `test_context_pilot.py`, the session-start hook tests, `test_monitoring_append_only_shards.py`, `test_settings_json_hooks_wiring.py`, ruff and mypy on the changed files. Each new test is run once against the unchanged code to see it fail, except 5 and 6.

After merge, by hand: the first real compaction of a listed seat on u24 has a `before` and an `after` row in the store.
