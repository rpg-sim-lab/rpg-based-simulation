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

# Investigation

## Writers (all append the bare `<week>/<kind>.jsonl` today)
| kind | writer | tree it writes into |
|---|---|---|
| manual_actions | `tools/agent-monitoring/manual_actions.py::_write` (prompt hook, tally, refusal) | relative `agent-working/agent-monitoring` (process cwd) |
| reset_boundary | `tools/sessions/reset_boundary.py::append_row` | `root` argument |
| role_boundary, governing_edits | `tools/sessions/boundary.py::write_event` (also `guard.py`) | relative (process cwd) |
| context_over | `tools/sessions/context_size.py::_append_row` | git top level of the payload's cwd |

## Readers found (tools/, .claude/, .github/, codebase/, src/, registries/, Makefile)
| reader | reads | change |
|---|---|---|
| `session_layer_report.load_family` (used by `generate_retro` for manual_actions, role_boundary, governing_edits) | bare file only | bare + shards |
| `generate_retro._reset_declarations` | bare file only | bare + shards |
| `reset_boundary.read_rows` (SessionStart clear advisory) | bare file only | bare + shards, ordered by `ts` |
| `manual_actions.load_refusals` | `*/*manual_actions.jsonl`, already both | none |
| `settings_freshness.unstaged_rows_other_trees` | fixed bare names for two kinds | add the five shard suffixes and the other three bare names |
| `week_close` | no fold; sweeps the main checkout's bare file | fold the five; sweep both names |
| `week_close_nudge` | counts shards of runs, events, tools, working_log | add the five, else a week holding only these is never listed |

Nothing reads `context_over`, `role_boundary` or `governing_edits` elsewhere. `src/` names none of the five. `tools/delivery` (`resync_main.sh`, `verify_record.py`) and `.gitattributes` work by directory or `*.jsonl` and need no change. `tests/tools/conftest.py` redirects `write_event` by family name, which does not change.

## Notes
- `resolve_write_target` costs file reads only when a row is written; the guard and the prompt hook write on a match, not on every call.
- The main checkout on a branch other than `main` writes `<branch>.<kind>.jsonl`, which the sweep does not take (the tools sweep has the same limit).
