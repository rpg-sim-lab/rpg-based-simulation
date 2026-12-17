---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY
tags: [ai]
---

# Investigation

Checked at main 3699fa408, host u24, 2026-12-17. "inspected" = read in source; "executed" = a command was run.
Items 2, 3 and 8 (search) are in investigation_search.md.

## Item 4: graph rebuild and build SHA
- executed: the shared graph says `built_at_commit` 13c1b130 (2026-10-27) and is 373 commits behind origin/main. The key is in graph.json and in GRAPH_REPORT.md line 14. So the SHA already exists; nothing shows it to a reader.
- inspected: worktrees link to the main checkout's graph (tools/graphify_link.py); the PostToolUse hook runs `graphify update .` only where graphify-out is a real directory, i.e. edits under src/ or tests/ in the main checkout. Seats work in worktrees, so the graph is rebuilt almost never.
- inspected: a user timer pattern exists (tools/sessions/systemd/project-sync.{service,timer}): a template, the owner installs it, with memory, CPU and nice limits.
- inspected: the host gate is /mnt/data2/rpg-measure/lib/busy_gate.sh, outside the repo (copies are stored under an M1 ticket's artifacts). `rpg_host_gate` returns 9 when a heavy job runs or MemAvailable < 3500 MB. It does not see `graphify`, so a measurement that starts during a rebuild cannot see it.
- not measured: how long a rebuild takes and how much memory it needs (graph.json is 98 MB). Needs a host slot; do it before the timer's limits are written.
- executed: the `graphify` on PATH on this host is 0.9.70, the pin is 0.9.104 (`make graphify-shim`).

## Item 5: write-time cap warning
- inspected: HANDOVER_CAP_CHARS = 8000 (tools/sessions/session_start_hook.py:40); the warning is printed only at session start (:143-148).
- executed: three live notes are over the cap today (rpg-designer 9613, testing-implementer 9575, test-architecture-reviewer 8549); agent-working-planner-u24 is at 7712.
- inspected: notes are written by Write/Edit and by shell commands. tools/agent-monitoring/retro_nudge_hook.py is already a PostToolUse hook on every tool that returns additionalContext, so the warning needs no .claude/settings.json change. It exits early once per session (the retro-nudge cooldown), so the cap check must run before that exit.

## Item 6: memory split (read-only; nothing was changed)
- executed: two directories under ~/.claude/projects: `-home-u24desktop-Working-rpg-based-simulation/memory` (147 files, newest 2026-10-06, no transcripts left) and `-mnt-data-Working-rpg-based-simulation/memory` (89 files, written today). One file name is in both (MEMORY.md) and its content differs; 146 names exist only in the old one.
- executed: /home/u24desktop/Working is a symlink to /mnt/data/Working, dated 10-05. The split is the leftover of that move, not a live double write.
- inspected: launch.py changes into the worktree and records `os.path.realpath`, so launched seats use the physical path.
- Worktree directories under ~/.claude/projects hold transcripts only; auto memory is keyed by the main checkout.
- not inspected: host ubuntu, where the audit found /home/vboxuser/Work -> /data/vboxuser/Work. A live split there is possible; it needs that host's seat.

## Ride-along (a): document classification list
- executed: 776 markdown files under docs/ outside docs/archive; 34 under docs/brainstorm, 14 with no `status:` line (matches the ticket's 14).
- inspected: tools/gate_checks/doc_drift.py already extracts cited paths (`cited_paths`) and reads at a pinned SHA. The dead-path measure is agent-working/stored_artifacts/sdlc-decisions/docs_truth_plan.md section 6.

## Ride-along (b): phase count
- executed: "10-phase" also stands in docs/plans/agent_infrastructure/session_layer_working_process.md:874. docs/architecture/doc_topic_map.md:102 records the same conflict (row C4) and should be updated with the fix.
- #1155 is open; the edit waits for its merge.
