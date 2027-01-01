---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS
artifact_type: investigation
tags: [ai, observability]
---

# Investigation: the status page

Read on 2027-01-01: the repository, the official Claude Code hooks page, and the records of a real session.

- **Hooks.** `UserPromptSubmit` also fires for turns that Claude Code starts on its own (peer messages, task notices), and its input has no field
  that says who wrote. `Stop` has `last_assistant_message`. `Notification` has `notification_type`, with `permission_prompt`. `SessionEnd` has
  1.5 seconds by default. `Interrupt` and `StopFailure` end a turn without `Stop`. Common field `agent_id`: a subagent.
- **Who wrote.** The session record has it: a user record of the owner has `origin.kind == "human"`. Peer messages have `peer`, task notices
  `task-notification`, a compaction summary `isCompactSummary`. So the owner's answer is read from the record, never from the prompt text.
- **Registered today:** `seat_hook.py` on `UserPromptSubmit`, `PostToolUse`, `PreCompact` and `SessionStart`. Nothing on `Stop`,
  `Notification`, `SessionEnd`, `Interrupt` or `StopFailure`.
- **`stop_advisory.py`** is called only from `seat_hook.py` for `Stop`, which no settings entry starts. Once `Stop` is registered it would
  block seats that ask the owner directly.
- **To reuse:** the seat lookup by session id (`guard.find_session_instance`), the queue and run readers (`seat_status.py`,
  `headless_runs.py`), the private-target check (`daily_report_post.checked_target`), the secret scan (`write_path_guard.scan_for_secrets`).
