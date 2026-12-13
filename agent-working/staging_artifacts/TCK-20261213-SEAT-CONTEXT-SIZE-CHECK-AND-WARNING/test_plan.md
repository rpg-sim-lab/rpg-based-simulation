---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING
artifact_type: test_plan
tags: [agent-monitoring, hooks, process-improvement]
---

# Test plan

All on fixture transcripts under `tmp_path`; no test reads `~/.claude` or writes the real monitoring data or session state.

## Proof Plan

| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | unit | fixture transcripts | hand-summed usage (owner formula, #1093 7665975124) | output tokens, sidechain rows, zero-usage rows and `subagents/` files do not change the number; newest transcript per name wins; a usage row behind a >256 KiB tool result is still found | pytest tests/tools/test_context_size.py |
| 2 | unit | captured stdout and shard file | ticket AC2 text | 249,999: no output, no row; 250,000: the exact text once and one row; second call: nothing; over (warns) -> under (re-arms) -> over (warns again, second row) | pytest tests/tools/test_context_size.py |
| 3 | unit | fault inputs | exit code and stdout | missing path, unreadable JSON, garbage stdin, unwritable shard: exit 0, no traceback | pytest tests/tools/test_context_size.py |
| 4 | unit | CLI on a fixture root | hand-picked over and under seats | `--over` lists exactly the over seats; `--json` holds the same numbers | pytest tests/tools/test_context_size.py |
| 5 | review | ticket text and message | the block in plan.md | present in the ticket, sent to the planner | read the ticket |
| 6 | unit | existing tests | tests/tools | no regression | the list below |

Also tested: a payload with `agent_id` is silent; the printed `hookEventName` equals the payload's event; an event with no check prints nothing, `SessionStart` among them; the seat_hook command line from the plan runs as written in a subprocess.

## Run list

`tests/tools/test_context_size.py`, `tests/tools/test_session_*.py`, every `git grep -l` hit in tests/ for `real_token_usage`, `token_report` and `settings.json`, tests/docs; ruff on the changed Python files; mypy_gate; `generate_registry.py --check`. Needs an rpg-planner host slot, asked through the lead.
