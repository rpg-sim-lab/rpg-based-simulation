---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE
artifact_type: test_plan
date: 2026-12-29
tags: [process-improvement, governance]
---

# Test plan

| Criterion | Proof |
|---|---|
| 1 length | `test_standing_instructions.py`: fails at 200 lines |
| 2 text not lost | plan.md table; the build script took the passages from the old file; the test checks their main parts and every path CLAUDE.md names |
| 3 ids findable | format check of both pages; the build compared every old id with the new pages |
| 4 pages per seat | `test_seat_notes.py` (which seat, reminder, old note), `test_compact_rules.py` (printed text, limits, a rule moved between pages) |
| 5 subagent and worker | one run each: a background worker and a subagent are asked for the closing steps; the transcript shows whether the skill was loaded |
| 6 reads | PR comments and the owner's answer on #1093 |

## Results on 2c95a34b29 (2026-12-29)
71 of the 72 files in tests/tools that name a changed part pass. `test_retrieval_baseline_metrics.py` needs more memory than the 1 GB of a light run and goes through the host queue with tests/docs, tests/agent_orchestration and mypy.
