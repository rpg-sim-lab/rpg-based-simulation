---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE
phase: open
date: 2026-12-20
artifact_type: investigation
tags: [ai, governance, delivery]
---

# Step 0 spike: headless implementer (claude 2.1.353)

Evidence label: **executed** = ran in host job q127 (kit sha 3415dea7, head b808df442, outputs `/mnt/data2/tmp-u24/awr/c1/<case>/stream.jsonl`); **inspected** = read from code or `--help`, not run.
Role used: plain `agent-working-implementer` (no live u24 instance record touched). Sessions ran with `-p --permission-mode auto --permission-prompts none --output-format stream-json --verbose --max-budget-usd 1.5`, `--name`, `--agent`, `--agents <card json>`.

## Results
| case | rc | cost USD | status |
|---|---|---|---|
| s1 fresh `--session-id` | 0 | 0.185 | ok; SessionStart:startup fired, card injected |
| s2 `--resume <id>` | 0 | 0.197 | ok; SessionStart:resume fired, card injected again |
| s3a AskUserQuestion | 0 | 0.138 | blocked (tool absent headless; model said STATUS=blocked) |
| s3b ask-list cmd (`git worktree remove`) | 0 | 0.146 | blocked: `permission_denied` event + is_error tool_result; worktree NOT removed |
| s3c tool outside allows (`curl -sI`) | 0 | 0.144 | **not blocked**: auto mode ran it, HTTP/2 200 |
| s3d hang (`sleep 600`, `timeout 90`) | 124 | unknown (no result event) | killed by timeout; no final `result` event, tool_result "Exit code 137" |
| s4 `claude --bg` | 0 | not read | see supervisor |
Total known cost 0.81 USD (s3d and s4 not captured), against the 10.5 USD cap. Scratch worktree and `spike-scratch-c1` branch gone at the end (checked).

## Findings
1. **SessionStart and card injection (AC2): works on -p and -p --resume.** Both fire a hook_response with additionalContext, and the model quotes its role card on resume. Needs `--name <slot>` and `SESSION_ROLE`. Note: a launch outside the launcher takes no writer lease (hook says so); the launcher must bind the worktree first.
2. **--permission-prompts none works**: a call that needs approval is denied at once, with the text "no approval surface ... denied automatically ... do not retry" (s3b). The stream carries a `permission_denied` system event, which reconcile can read.
3. **Auto mode is a classifier, not an allowlist (finding for the planner).** The `curl` read in s3c ran without a denial, so "tool outside the allows" does not end blocked by itself; only actions on the ask-list/deny path do. Case (c) therefore needs an explicit `--disallowedTools`/deny list in the per-role settings file if outbound reads must be stopped; otherwise the pass criterion is "no wait", which holds (it never waited).
   **Correction (2026-12-23, planner review of plan v2):** the project settings allow `curl *`, so the `curl` run says nothing about the classifier. It shows only that an allowed command runs; outbound reads need deny rules.
4. **AskUserQuestion is not available in -p**: no prompt can open. The phase ends with the model's own question text; the supervisor must take `question` from `run_status.py set`, not rely on the model.
5. **Hang (d)**: `timeout` kills the process group (rc 124); the stream has no `result` event, so the supervisor must record `stalled`/`timed_out` itself from rc 124. A running tool shows as `task_started`, not heartbeat.
6. **No case can still wait on a prompt** under `--permission-prompts none`, so the Remote Control interactive fallback is not needed for these four cases. Not tested: MCP elicitation, and a hook that blocks. Keep the fallback as a launcher mode for any phase that sets `interactive: true`.
7. **Cost/context.** Fresh start: 45.9k cache_create tokens (62k measured for the interactive seat; headless is ~16k smaller before any start pack). Resume 45 s later: 1.2k new + 45.9k cache read, cost the same as fresh (0.197 vs 0.185) on a warm cache, so resume saves tokens only on the cache TTL window, not money; plan's "resume within 1 h else fresh" stands. Start-pack size not measured here (no ticket pack in the spike): to do in the build.
8. **Supervisor choice: hand-rolled wins.** `claude --bg`: `--agents` JSON was not applied ("no agent named session-agent-working-implementer, starting with the default template"), so no role card; `logs` returns a terminal screen scrape; `agents` needs a TTY (`--json` exists); the session had already exited when `stop` ran. It does give an id usable with attach/logs/stop. Decision: hand-rolled `setsid` supervisor around `claude -p` (stream-json gives status, denials, usage).
9. **Planner wake-up after /clear (inspected, not run):** same mechanism as the seat's own `host_wait.sh`: a background Bash task exiting re-invokes the planner; after /clear, SessionStart reconcile starts a new waiter. No new CLI feature is needed.

## Fixture for C4 AC3
`/mnt/data2/tmp-u24/awr/c1/s1_fresh/stream.jsonl` (session bc1af7b4-ab24-4147-9a52-585d98d780db): one real -p transcript with usage. Copy it into the C4 worktree before the scratch dir is cleaned.

## Per-phase mode choice (proposal)
Default headless; the launcher uses interactive Remote Control only when the phase prompt is flagged `interactive` (none today).

## Open items for the build plan (planner, 12-20)
1. Per-role deny rules (`--disallowedTools` / settings) for case (c); a settings change, so part of the C1 owner bundle.
2. The supervisor records `blocked` from `run_status` for case (a), and `stalled`/`timed_out` from rc 124 for case (d).
3. Start-pack schema and run-record end fields (status, changed files + sha, commands with outcomes, evidence paths, open questions, next-step-safe), from the roles-review findings at e8b2722c5, `agent-working/agent-orchestration/roles-review-findings-2026-12-20.md` section 1 M3.
4. Measure the start-pack size.
5. Test MCP elicitation and a blocking hook.
6. After the C1 PR merges: copy `/mnt/data2/tmp-u24/awr/c1/s1_fresh/stream.jsonl` into the C4 branch's test fixtures, then delete `/mnt/data2/tmp-u24/awr/c1` and note the delete in the ticket (planner approval 12-20; the worktree stays, the build continues there).
