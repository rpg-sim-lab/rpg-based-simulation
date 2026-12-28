---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE
artifact_type: plan
date: 2026-12-29
tags: [process-improvement]
---

# Plan: TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE

## Step 1: one rule for which sessions count
1. In `real_token_usage.py` add one function that says for a transcript whether its session belongs to this repository, and use it in `iter_transcript_files`. `seat_rows` in `context_size.py` calls the same function. Remove `PROJECT_GLOB_HINT` as the only test.
2. A start folder under a scratch or probe folder (its name contains `scratchpad` or `probe`) never belongs. Otherwise a session belongs when one of these is true: its start folder has the repository's name (as today); its working folder is in `git worktree list`; the transcript names a roster seat; its session id is in the headless run records.
3. A subagent transcript follows its parent session.
4. Read only the first rows of a file that the folder name does not decide, and decide once per session. `context_size.py` runs in a hook: its in-session path must not become slower and must not call git.
5. Give the callers the start folders read and left out, with the number of transcripts. The token report prints them; the paths are shown as folder names only.

## Step 2: a price per model
1. `token_cost_weights.json`: one row per model with the price of each token class, the source link and the date read. Values: the ticket's Assumptions section. Only models listed there get a row. Keep the noise band, the label and the note.
2. Keep the model on each message in `token_report.py`; the cost of a message uses its model's row.
3. A model without a row: its tokens are counted, its cost is not, and the report names the model and its token count. No default price.
4. The unit of the modelled cost changes from input tokens to USD. Say so in the report's cost line and in the README.

## Step 3: docs
`docs/agent-monitoring/README.md`, "Token Report per Ticket, Seat and Stage": which sessions count, the price table, and one line that the baselines written before this change are too low for builders and too high for long sessions. Do not recompute them.

## Scope guards
No change to the per-PR matching (next ticket), to the in-session context warning's limits, or to any hook setting. No figure from a real run in any file.

## Acceptance map
AC1: step 1. AC2: step 2. AC3: the planner, on the host.
