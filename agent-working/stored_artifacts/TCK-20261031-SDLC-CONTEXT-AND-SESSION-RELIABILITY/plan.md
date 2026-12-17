---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY
tags: [ai]
---

# Plan

Evidence: investigation.md (items 4, 5, 6, ride-alongs), investigation_search.md (items 2, 3, 8). One PR, branch agent-working-context-session-reliability. No src/, mechanics, engine, parity, CLAUDE.md or settings.json change.

## Order
1. Ride-along (a): classification list.
2. Item 2a: count a doc_id once per channel.
3. Item 2b: down-weight history and status-less brainstorm.
4. Item 3, item 5, item 4, item 6.
5. Item 8: E3 after-runs. Ride-along (b) once #1155 is merged.

## Item 2
- 2a `tools/hybrid_retrieval.py`: keep the first (best) row per doc_id in each channel before fusion. A defect fix on its own: ticket, investigation and working-log rows share an id and their scores add up.
- 2b same file: multiplier after fusion, before the top_k cut (start 0.5) for `status: historical`, and for missing status under docs/brainstorm/, read from frontmatter at query time, cached by mtime. No penalty when the query names the document (ticket id, path, or all non-date slug tokens). Return `authority`, `status`, `kind` in MCP results (`tools/search_mcp.py`), and apply the same to the lexical-only path.
- No index rebuild.
- **Ruling needed (R1):** the owner's words are "historical plans and status-less brainstorm documents". Most documents outranking the right one are done tickets, investigations and working-log rows, which have no status. Recommended: ask the owner to include them (plan section 26 does), as one constant. Without that yes, ship the literal wording and report the numbers.

## Item 3
`tools/search_mcp.py`: when the server's own checkout is not the index owner, add `not_indexed: "this worktree's branch content is not indexed; results are from <root>"` next to `stale`; same field in search_health; one stderr line in `tools/knowledge_search.py` query. Verify the root inference on a live worktree server.

## Item 4
- `tools/sessions/graph_rebuild.py`: run in the main checkout only. Skip (exit 0, one line why) when the branch is not main, when the host gate file (env override, default /mnt/data2/rpg-measure/lib/busy_gate.sh) says busy, or MemAvailable is low. Then `graphify update .` and `graphify_prune.py` with the pinned graphify.
- `tools/sessions/systemd/graph-rebuild.{service,timer}`: template with Nice, CPUQuota, MemoryMax, like project-sync. The owner installs it (**owner ask R2**); no seat installs or starts it.
- SessionStart line: "shared graph built at <sha>, N commits behind origin/main", read from GRAPH_REPORT.md (not the 98 MB graph.json).
- Before writing the limits: one measured rebuild (time, peak memory) in an rpg-planner slot.
- Known limit: the RPG gate cannot see graphify, so a measurement starting mid-rebuild is not protected; the caps and a short run are the only mitigation.

## Item 5
`tools/sessions/seat_notes.py`: `cap_warning(path)` using the same 8000 as the start hook. `tools/agent-monitoring/retro_nudge_hook.py` calls it before its once-per-session exit, for Write/Edit on `.claude/handover/<seat>.md`, or a shell command naming one that changed in the last minute. Warn only. No settings.json change.

## Item 6
- u24: no live split (the old directory stopped on 10-06, after the 10-05 symlink move). Recommend no move, merge or delete. If the owner wants the 146 old-only files reviewed, that is a separate read-only task with the file list.
- Code: a SessionStart line when the session's cwd is not its resolved path, and one line in docs/guidelines/agent_working_environment.md (start from the resolved path). This is for ubuntu, which I could not inspect.

## Item 8
Re-run the same 20 + 3 queries after 2a alone and after 2b, on one index, by running the worktree's search code in process (the shared server runs main's code). Needs a host slot (model load). Report numbers and proposed thresholds; the owner sets the share.

## Ride-along (a)
`tools/search/doc_classification_list.py`, read-only: status, last commit date, dead-path count (docs_truth_plan.md section 6, pinned SHA), and "restates" = another document with a largely overlapping title or H1 (method and limits printed). Output committed in stored_artifacts. Send the 14 to rpg-planner-ubuntu.

## Ride-along (b)
docs/guides/delivery_process.md tier table (11-phase; Document-Update in the hotfix row), plus session_layer_working_process.md:874. The C4 row of docs/architecture/doc_topic_map.md is dropped (planner ruling R3).

## Files
tools/hybrid_retrieval.py, tools/search_mcp.py, tools/knowledge_search.py, tools/sessions/graph_rebuild.py (new), tools/search/doc_classification_list.py (new), tools/sessions/{seat_notes.py,session_start_hook.py,systemd/graph-rebuild.service,systemd/graph-rebuild.timer}, tools/agent-monitoring/retro_nudge_hook.py, tests/tools/ (below), docs/guides/delivery_process.md, docs/guidelines/agent_working_environment.md, docs/guidelines/session_roles/handover_notes.md, docs/plans/agent_infrastructure/session_layer_working_process.md, the three tickets and artifacts.
