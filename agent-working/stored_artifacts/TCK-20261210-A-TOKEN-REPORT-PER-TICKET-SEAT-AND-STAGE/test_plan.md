---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE

`tests/tools/test_token_report.py`; 3 synthetic transcripts in tmp_path (two main, one subagent), fake PR
metadata, no `gh`, no real transcript. Totals are asserted against hand sums written in the test.

| Case | Checks |
|---|---|
| per-seat, per-trigger, per-PR totals | AC1 |
| one message over several lines with repeated usage, and one id copied into a second file | counted once |
| tool_use on a later line only | seen by relay and stage rules |
| window by record timestamp, file mtime newer | old message excluded |
| queued_command mid-turn | trigger unchanged, reference counted |
| relay turn vs peer turn that edits | relay share |
| PR by branch before merge; after merge by mention only; two PRs named | split, no double count |
| unnamed session, subagent file | seat naming |
| sentinel strings in prompt, reply text, tool input, tool result, queued prompt, PR body, a broken line | none in stdout or stderr (AC3) |
| missing root; `gh` failing | exit 0, stated as unavailable |
