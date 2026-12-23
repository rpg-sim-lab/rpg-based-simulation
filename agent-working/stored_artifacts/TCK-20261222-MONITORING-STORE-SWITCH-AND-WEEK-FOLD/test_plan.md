---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD
artifact_type: test_plan
tags: [process-improvement, agent-monitoring]
---

# Test plan

All in `tests/tools`, scratch clones and repositories only (no test may write the real store).

| AC | test |
|---|---|
| 1 | not a unit test: compare output recorded per host, each `git_only` batch explained |
| 2 | not a test: owner decision recorded before the flip commit |
| 3 | export twice adds no line; a second clone with its own host id adds only its file; a git file that is not a prefix is refused; a partial last line is not exported; equal rows stay equal in number |
| 4 | retro text for one week is identical from (a) shards, (b) `only/` unexported, (c) exported, (d) half exported. token_report reads transcripts, not these rows: stated, not tested |
| 5 | `store`, write, `shards`, write, export: every row in git once |
| 6 | README lists the lagging readers |
| mixed trees | one row written each of the three ways, close: 3 |
| readers | each changed reader sees an `only/` row; a test data root reads no store |
| writer | `only/` unwritable: row lands in git, hook exits 0 |
| close/nudge | `@store` files are neither folded nor counted as leftover shards; nudge names a host's unexported finished week |

Also every test naming a changed module (the week-close, retro, hand-closure, reset-boundary, session and delivery
files), on the light launcher in batches. `test_monitoring_store.py:110` and the subdirectory-cwd test change with the flip.
