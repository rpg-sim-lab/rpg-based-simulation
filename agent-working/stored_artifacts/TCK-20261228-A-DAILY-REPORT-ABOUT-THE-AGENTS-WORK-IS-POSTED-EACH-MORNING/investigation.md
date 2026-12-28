---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING
date: 2026-12-28
---

# Investigation

- **Transcripts** (`~/.claude/projects/<folder>/**/*.jsonl`): usage, model and time are on `assistant` rows; one message is written on several rows with the same `message.id`, so count each id once. Seat name: a row with `agentName` or `customTitle`. Helper agents: path holds `/subagents/`. Worker sessions: session id equals `session_id` of a run record (`token_report_runs.load_runs`). A compaction is a row with `isCompactSummary` true. A peer message is a `user` row of the main session whose text starts with a `<cross-session-message from` block; count by `uuid`. About 750 files changed in the last 9 days.
- `real_token_usage.iter_transcript_files` matches only `*rpg-based-simulation*`, so seats started under `/mnt/data2/rpg-wt` are missed. The report needs its own folder patterns (data); probe folders (`tmp`, `probe`) stay out.
- **Prices** per million tokens (read 2026-12-27, platform.claude.com model pages): Opus 5.6 input 4, output 20, cache write 5 (5 min) and 8 (1 h), cache read 0.20; Sonnet 5.6 2, 10, 2.50, 4, 0.10. `token_cost_weights.json` has one weight set for all models with cache read 0.1; other tools use it, so its present keys stay.
- **Worker runs**: `run.json` in `<git common dir>/session-roles/_runs/<ticket>/<run>/`, fields `status` (ok, question, blocked, waiting_host, failed, stopped, ...), `started_at`, `ended_at`, `cost_usd`, `denials`, `seat`, `ticket_id`, `phase`.
- **Closing checks**: `gate_verdicts` rows in the monitoring store and the weekly files. `gate_ledger.load_rows`, `resolved_view` and `unresolved` exist. A FAIL with `blocking` false holds report-only findings and is no failure: the three "closed with a failed check" tickets of 27 Dec are such rows. Rows of ticket ids without a file on main (`TCK-X`) are test rows.
- **Tickets**: `git ls-tree` of `origin/main` at the last commit before the start and the end of the day; ticket fields from the file; last touch of an in-progress ticket from `git log -1`.
- **PRs**: `gh pr list --state merged --search merged:<a>..<b>`; failed checks from `actions/runs?branch=`; about 2 calls per PR for one day.
- **Disk**: `tools/sessions/disk_headroom.free_bytes`.
- **Timer**: `tools/sessions/systemd/project-sync.*` are templates the owner installs; `tests/tools/test_project_sync_systemd_templates.py` checks them. No CPUQuota (ubuntu, 2026-12-27).
- **Claude run**: `claude -p --tools "" --strict-mcp-config --setting-sources "" --disable-slash-commands --no-session-persistence --model sonnet --max-budget-usd --output-format json --json-schema` exist in 2.1.358. Without tools it can only return text.
- The lead's throwaway scripts and the approved sample gave the figures of the approved sample; its form without figures is `approved_form.md`.
