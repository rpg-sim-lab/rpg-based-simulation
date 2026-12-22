---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT
artifact_type: test_plan
phase: inprogress
date: 2026-12-22
tags: [process-improvement]
---

# Test plan

`tests/tools/test_context_pilot_report.py`, made-up transcripts in `tmp_path`, run with `tools/sessions/host_queue/v5/rpg_light.sh`.

- ITE: the 1h/5m split, and the no-split fallback.
- Rows: duplicate `requestId` counted once; sidechain and context-0 rows skipped.
- Compaction: idle at exactly 45 minutes, window-triggered below; a second compaction starts a new segment; no crossing gives 0 before.
- After side: stops at the last note or rules read within 10 requests; one request when there is none; Bash `cat`/`head`/`sed` count, a write or `sed -i` does not; the 10-request upper bound.
- Compaction call: warm, cold and unknown cache cases.
- Comparison: idle and `manual` compactions stay out of the totals; a window one at 247k is in with before 0; none left gives "unanswered".
- Window: boundaries before `--since` or after `--until` are left out; seat name matched exactly (`testing-implementer-2` is not a pilot seat).
- `precompact` rows: same row in two worktrees counted once; a bad line is skipped.
- Privacy: a marker string placed in message text appears in no output.
- Read-only: no file under the inputs changes; only `--json` writes.
