---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE
artifact_type: test_plan
date: 2026-12-29
tags: [process-improvement]
---

# Test plan: TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE

Fixtures only, in `tmp_path`; no real transcript.
1. A session in a worktree outside the repository folder counts, once through the worktree list, once through its seat name with the folder gone, once through its run record; `seat_rows` shows it.
2. An unrelated project's session does not count. A probe folder with a roster seat name does not count.
3. A subagent file follows its parent, both ways.
4. The report lists folders read and left out with counts.
5. Two models with equal tokens cost in the ratio of their prices; an unknown model is named and adds no cost.
6. Existing tests of token_report, its cut metrics, real_token_usage, context_size, context_pilot_report, skill_list_report and startup_inventory still pass.
