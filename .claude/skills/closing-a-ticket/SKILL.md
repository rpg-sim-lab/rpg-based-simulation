---
name: closing-a-ticket
description: The steps that finish a ticket and the definition of done. Use before you move a ticket to agent-working/tickets/done/, before you run close_ticket.py, before you say that a ticket is finished, and when you close by hand without the implement-ticket workflow.
---

# Closing a ticket

These are project rules, as binding as `CLAUDE.md`.

## After Work

- Finish ticket, move to `agent-working/tickets/done/`.
- If the ticket originated in a `agent-working/tickets/todos/{folder}/` subfolder:
  - Delete the source file from the subfolder (`rm agent-working/tickets/todos/{folder}/{ticket_id}.md`).
  - When **all** tickets in the folder are done, move the **entire folder** to `agent-working/tickets/done/{folder}/` — this preserves `SEQUENCE.md` and any folder-level metadata (`mv agent-working/tickets/todos/{folder}/ agent-working/tickets/done/{folder}/`). Never leave a completed folder's skeleton in `agent-working/tickets/todos/`.
- Update related docs.
- Clean up only the run data your own session wrote: `python3 tools/gate_checks/done_checker_static.py --clean-data-runs --path <run_id>` (repeat `--path` per run; paths are relative to `data/runs/` or `reports/release_proof/`; it refuses empty, wildcard and absolute paths). Never `rm -rf data/runs/*`: other sessions write there concurrently, and `clean_data_runs_early` now only reports, it deletes nothing.
- Verify no leftover temp files remain.
- If any files under `docs/` were created or modified: run `make knowledge-index-update` to keep the agent context search index current.
- `docs/REGISTRY.yaml` is a generated local copy, not a tracked file (it is in `.gitignore`). Nothing stages it at ticket close and no merge driver or hook regenerates it. Readers go through `tools/registry_cache.py`, which rebuilds a per-worktree cache on demand; `make docs-registry` writes the local copy for `grep`. A closing ticket must be tracked or staged (`git add`) before the done-checker's `registry_entry_regenerated` check can see it.
- **Stage every changed file under `agent-working/agent-monitoring/`** in the closing commit; never leave one unstaged. Most hook-written rows go to the host store and not to your branch, but any that do appear there are committed too. A week close commits everything it changed: the weekly files, the removed shards, the `<host-id>@store.*` exports and `agent-working/tickets/working_log.csv` (`docs/agent-monitoring/README.md`).
- **If you override or stop on a blocking gate verdict instead of fixing and re-running it, record it:** `python3 tools/agent-monitoring/gate_ledger.py outcome --gate-verdict-id <id> --outcome overridden|stopped [--note ...]` (`gate_ledger.py list --unresolved` shows the open ids). Recording is bookkeeping, not permission: the rule against editing an artifact to make a gate pass is unchanged. See `docs/guides/delivery_process.md` ("Recording what you did about a gate verdict").
- **Closing by hand (without the `Workflow` pipeline): run one command** after moving the ticket to `done/`: `python3 tools/gate_checks/close_ticket.py --ticket-id <TCK-ID> [--review-ref <PR#>#<comment id>]`, followed by the closure arguments (`--tier`, `--title`, `--log-summary`, `--path-reason`, `--events`; full example in `docs/agent-monitoring/README.md`, "Recording coverage for a hand-orchestrated closure"). It records the run, its events and the working-log row, records the review, and runs done-checker, the frontmatter check, the mechanism-registry check and the docs search, then prints one verdict. Never write the working-log row yourself. `--path-reason owner_directed` needs `--path-note "<why>"`. Fix a `FAIL`; read each `WARN` and update the docs the search names. Once the planner's PR comment exists, run the command again with `--review-ref` (standard tier); it does not record the closure twice. A monitoring write failure must never fail the workflow.
- Before proposing `/clear` or ending a session at a natural stopping point — a ticket closed, a `Workflow` run finished and its results recorded, a plan or batch handed off, or a wait begun on another session's report — evaluate the reset boundary per `docs/guides/agent_session_reset_boundaries.md` — don't assume a stopping point is safe without checking it against that map.
- Over 250k context: reset at the next non-critical stop and take no new step or task until reset. Exception: a seat launched with the compaction window finishes its current step, starts no new ticket and does not ask for `/clear`; compaction comes by itself, and at 275k without one the reset rule applies again. Send heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent and keep only its summary (`docs/guides/agent_session_reset_boundaries.md`, "Over 250k context").
- A disposable background worker (`docs/guides/cross_session_messages.md`, "Headless workers") exits at the end of its step: it keeps no handover note and the two reset rules above do not apply to it.

## Definition of Done

A task is not done unless all are true:

- Implementation matches accepted scope
- Architecture constraints were respected
- Ticket is updated and moved to `agent-working/tickets/done/`
- Artifacts are complete in `agent-working/stored_artifacts/{ticket_id}/`
- Tests were run and updated
- Docs were updated if behavior changed; a found behaviour defect gets a limits line citing its ticket in the same change (`docs/guides/delivery_process.md`, "Docs as the review source")
- Working log row was added (`close_ticket.py` writes it)
- No important decision is undocumented
- Repo state is consistent
- Run data this session wrote under `data/runs/` and `reports/release_proof/` is cleaned by run id (the Verify check `data_runs_clean` is advisory and lists what remains; it does not fail the close)
- No known material gap is left unstated
- Agent monitoring records written: run entry in `agent-working/agent-monitoring/data/YYYY-Www/runs.jsonl`, at least one event in `agent-working/agent-monitoring/data/YYYY-Www/events.jsonl` _(guaranteed by workflow — not verified by done-checker)_
- Frontmatter valid in the ticket and its artifacts (script-checked by `done-checker`'s `frontmatter_valid` condition)
