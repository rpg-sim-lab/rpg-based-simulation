---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE
artifact_type: investigation
date: 2026-12-29
tags: [process-improvement]
---

# Investigation: TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE

## Findings
- `PROJECT_GLOB_HINT` in `real_token_usage.py` picks transcripts by the name of their start folder. It feeds `iter_transcript_files` (token_report, context_pilot_report, skill_list_report, startup_inventory, collect) and `seat_rows` in `context_size.py`.
- Workers and seats started in a worktree outside the repository folder have a start folder without the repository's name, so all of them are skipped.
- The worktree list alone cannot decide: the folder of a finished worker is removed, its transcripts stay. The transcript itself names the seat, and the headless run records name the session.
- Probe repositories were used with real seat names, so the seat name alone would let them in.
- `token_cost_weights.json` has one weight set. Each assistant row of a transcript names its model.
