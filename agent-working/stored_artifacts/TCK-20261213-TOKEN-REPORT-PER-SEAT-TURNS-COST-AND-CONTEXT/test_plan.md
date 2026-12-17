---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT
artifact_type: test_plan
tags: [agent-monitoring, process-improvement]
---

# Test plan: TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT

Synthetic transcripts only, in `tests/tools/test_token_report.py`.

## Proof Plan
- Behaviour: per-seat turns, peer share, tokens per turn, turn-end context, 250k count, subagent tokens; compare; JSON.
- Proof: unit tests on fixtures with hand-computed numbers.
- Would fail if: context took the first message or counted output tokens; subagent messages entered turns or context; a turn at the cut fell on the wrong side; JSON and table disagreed.

## Cases
1. AC1: two seats, turns of several messages with growing context, one peer turn, one bg turn; each column asserted.
2. AC1: a subagent file under one seat with a very large context changes only the subagent column.
3. AC1: a non-roster session lands in `(other sessions)` and its name is absent from the output.
4. AC1: a duplicated message id is counted once; a turn with no assistant message is not a turn.
5. AC2: a cut splitting the fixture, one turn exactly at the cut.
6. AC3: `--json` file read back equals the computed dict and the table's numbers.
7. The existing sentinel check (no message text in output) also covers the new table and the JSON file.
8. AC5: this file, every `git grep -l` hit for the module, ruff, mypy gate.
