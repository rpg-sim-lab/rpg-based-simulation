---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE
artifact_type: plan
tags: [ai, governance, delivery]
---

# C1 build plan: fresh disposable headless workers

agent-working-implementer-u24, 2026-12-23. For planner review before any code. Evidence: **inspected** (source and text read);
the headless facts are **executed** results of the step 0 spike (investigation.md). Nothing was run for this plan.

Inputs: ticket; investigation.md; epic plan 19902700f sections 1.1-1.6; owner #1093 7881373782 (item 2: each bounded step starts
a new background worker that writes one durable run record and exits; the runtime handles the lifecycle, planners decide the
next work; no persistent implementer sessions, no routine lifecycle management, and not moved from the lead to the planners)
and 7881864527.

## 1. What 7881373782 changes against 19902700f

| Section | Verdict | Detail |
|---|---|---|
| 1.1 Identity | kept / changed | Kept: roster slot `<role>-N`, `--name` = slot, per-ticket worktree under `<main>/.claude/worktrees/`, ticket in run state. Changed: a slot is held only while one worker runs; the next step takes any free slot. |
| 1.2 Supervisor | kept / changed / dropped | Kept: detached `setsid` supervisor, record written before the child, `timeout` + budget cap, stream-json, `--wait`. Changed: one worker = one step; the supervisor itself closes the run and frees slot and lease, so the planner has nothing to tidy. Dropped: resuming the next phase. |
| 1.3 Permissions | kept | `--permission-mode auto --permission-prompts none`, never bypass; denied call = `blocked`. Spike: auto mode is a classifier, so outbound tools need deny rules (section 5). |
| 1.4 Run state | changed | One record per worker run (not per ticket with phase logs keyed to a session). `run_status.py` is not built: C2 shipped `status_lines.py`. Re-binding "a resumed phase" is dropped. |
| 1.5 Start pack | kept / dropped | Kept: size-capped pack, path in the prompt, measured. Dropped: "resume within 1 h else fresh" and `--resume` altogether (spike: resume cost the same as fresh, 0.197 vs 0.185 USD). |
| 1.6 Parallelism | kept | Per role `max_sessions`, per host 3 headless runs, RPG measurement lanes serial. |

Consequences: no `--resume`, no interactive Remote Control fallback mode (spike: no case waited; MCP elicitation and a blocking
hook still untested, section 6). `--stop` stays for the exceptional case only. `--end` is for worktree removal only.

`phase` stays as a label (plan, build, fix, measure-read); a `step` string says what this one worker does.

## 2. Run record

**Location:** `<git-common-dir>/session-roles/_runs/<ticket_id>/<run_id>/`: `run.json` (the record), `stream.jsonl`, `report.json`,
`prompt.md`. `<run_id>` = UTC stamp + slot. Outside the work tree. `seat_status._run_tickets` already reads `_runs/**/*.json` for
`seat` and `ticket_id`, so it works unchanged; no second store.

**Schema (dataclass `RunRecord`, `v: 1`):**
- identity: `run_id, ticket_id, seat, role, phase, step, planner, session_id, worktree, branch, base_sha`
- process: `supervisor` and `child` (`state.ProcessId`), `started_at, deadline_at, max_budget_usd`
- state: `status, ended_at, rc, denials[] (tool, command), peak_context_tokens, cost_usd`
- end fields (roles review M3): `head_sha, changed_files[], commands[] (cmd, outcome), evidence[], question, question_for,
  open_questions[], next_step_safe (yes|no), waiting_job (qNN)`

**Writers:** `run.json` has one writer at a time: the supervisor; reconcile and `--stop` only under the run's lock and only when
the rule below allows. The worker never writes it: it calls `headless report` (a CLI, not a file edit under `.git`), which writes
`report.json`; the supervisor merges it.

**Status:** `running` → one of `ok, question, waiting_host, blocked, failed, stalled, died, stopped`.
Final status, first match: stopped by `--stop` → `stopped`; any `permission_denied` event → `blocked`; rc 124 → `stalled`
(`timed_out` noted); no `result` event or an error result → `failed`; else the report's status (`ok, question, waiting_host,
blocked, failed`); no report → `failed` ("no report").

**Reconcile** (`--runs` and `--wait` call it; the planner's SessionStart call is PR2):
- `running`, supervisor and child both dead → `died`, slot and lease freed.
- supervisor dead, child alive → `died`, slot and lease stay held; the output says to run `--stop`. Reconcile never kills.
- supervisor alive, stream log quiet > 20 min (above the 10 min Bash maximum, since a long tool call writes nothing) → `stalled`;
  the supervisor's final write replaces it.
- anything not `running`/`stalled` is never changed.

**Reused, by name:**
- `state.state_root`, `state.process_identity`, `state.is_live`, `state.write_bound_worktree`, `state.take_lease` (via the
  SessionStart hook), `state.release`, `state.release_lease`, and its `_atomic_write` / `_locked` helpers.
- `status_lines.post`: on a final status the supervisor posts one line to `planner` (`kind=status`; `question` with
  `requires_action` for a question). `status_schema.STATES` has all the states except `stopped`: add it.
- `seat_status.py`: read side for the lead, unchanged.
- C3: the worker asks with `host_ask.sh` under `SEAT=<slot>`. It cannot approve its own job: `approve._planner_path_checks`
  refuses a non-planner. (`resolve_approver`'s `per_ticket` refusal only takes effect once C5 sets `lifetime`.) Waiting: `host_wait.sh <id> 1200`; on rc 3 the worker reports `waiting_host` with the id and exits. The
  planner starts a `measure-read` or `fix` worker when the job ends. No change to the queue.
- `launch.py`: `resolve_target`, `agent_definition`, `build_command` (without `--resume`), `bootstrap_worktree`,
  `ensure_worktree`, `preflight`.

**Lifecycle:** created before the child starts; final when the supervisor exits; logs pruned 14 days after the ticket's PR merges
(PR2). `report.json` and `run.json` are kept.

## 3. Smallest first PR, and the second

**PR1: start, watch, stop one worker on one real ticket.**
- `headless start --role --ticket --phase --step [--worktree] [--timeout] [--budget]` (build refuses without plan.md).
- `headless report`, `headless wait <ticket>`, `headless runs`, `headless stop <ticket>`.
- Reconcile (`died`, `stalled`), slot and lease handling, run record, status line at the end.
- Start pack v1: paths of ticket, plan.md, test_plan.md, the step text and the worker rules; its size measured.
- `max_sessions` 2 for the aw implementer role on u24 (slot 1 is held by the long-lived seat until C5).
- Worker rules travel in the start prompt, not in the function cards (the cards are shared with long-lived seats until C5):
  one step; no /clear or restating; a denied call means stop and report `blocked`, never work around; no pytest outside the
  queue or rpg_light; commit locally, never push or open a PR; report, then exit.

**PR2:** `--end` (the four D4 checks) with the authority entry; planner SessionStart reconcile line naming open runs and the
`--wait` to run (a hook cannot start the waiter itself); log pruning; `lifetime` and `phases` roster fields; other domains'
`max_sessions`; SessionStart trims and `--strict-mcp-config`; designer subscriber status line.
**C5:** function cards, flipping `lifetime`, retiring long-lived implementer seats under retirement contract 7884291197
(parallel run, rollback).

**Departures from the ticket (need your yes):** function cards and the roster `lifetime`/`phases` fields leave PR1; the
`--headless/--runs/--stop` flags become a `headless` module (launch.py is already 547 lines).

## 4. Failure cases

| Case | Behaviour |
|---|---|
| Supervisor killed | Reconcile: `died`. A live child keeps slot and lease until `--stop` kills its process group (identity checked first, so a reused pid is never signalled). |
| Planner /clear mid-run | Supervisor is detached and unaffected; the waiter dies with the session. `headless runs` shows the run; the planner starts `wait` again (PR2 prints the reminder). |
| Denied call | `permission_denied` in the stream → `blocked` with the command in `denials`, whatever the worker reports. |
| Timeout | `timeout` kills the group (rc 124, no result event) → `stalled` + `timed_out`; work stays uncommitted in the tree and `changed_files` lists it. |
| Two launches for one slot | Slot claim = flock on the slot, then check for a `running` record or a live instance, then write `run.json`, all inside the lock. The second takes another free slot or is refused; no queueing in PR1. |
| Two runs for one ticket/worktree | Refused: an open run for the ticket, or a lease held by another slot. |
| `--end`, dirty or unmerged tree (PR2) | Refuses unless all four hold: run closed, PR merged (`gh`; unreadable = no), `git status --porcelain` empty including untracked, branch merged (squash: PR head == branch head). Never `--force`; it names the failed check and changes nothing. |
| Budget exhausted / API error | error result → `failed`; the planner decides. |
| Worktree left dirty by a failed step | Next worker on the ticket is told so in its pack; nothing is reset or deleted. |

## 5. Permission needs (list only; an owner bundle; nothing applied or tried on live settings)

1. Deny rules for headless implementers, in `registries/headless/<role>.json` passed with `--settings`: `git push`, `gh pr
   create/merge/edit`, `gh api` write methods, `curl`, `wget`, WebFetch, `claude`, `launch.py`/`headless start`, `git stash`,
   `git worktree add/remove`, edits to `.claude/settings*.json`, CLAUDE.md and `registries/session_authority.yaml`.
2. The planner being allowed to run `headless start` (it spawns an unattended agent; auto mode may refuse). Not tested.
3. PR2: the D4 entry in `registries/session_authority.yaml` for `--end`, limited to per-ticket worktrees whose checks pass.
4. Extra allows only if a real run shows a denial that the step needs.
5. No `.claude/settings.json` change and no CLAUDE.md change in C1.

Question for review: with push denied, the planner pushes and opens PRs (as it does for PR branches today). Is that intended?

## 6. Files, tests, revert, acceptance criteria

**Files (PR1):** new `tools/sessions/headless_runs.py` (record, slot, reconcile), `headless_supervisor.py` (spawn, stream
parse, finalise), `headless_cli.py`; edited `launch.py` (share helpers; `build_command` for `-p`), `status_schema.py` (`stopped`),
`registries/session_roles.yaml` + regenerated cards; `registries/headless/agent-working-implementer-u24.json` (owner bundle);
tests; a short section in `docs/guides/cross_session_messages.md`.

**Tests** (`tests/tools/test_session_headless_*.py`, tmp state root, a fake `claude` script, no real launch): command build;
slot claim incl. two concurrent starts; lease taken and released; status decision table; denial and result parsing from trimmed
spike streams; reconcile → died / stalled; final status never overwritten; stop kills only a matching process identity; build
refused without plan; report merge. Run by rpg_light or the queue.
**One real run** (after review and bundle item 1-2, as a queued host job): one small aw ticket, plus the two untested cases
(MCP elicitation, blocking hook; open item 5) and the start-pack size (item 4).

**Revert:** revert PR1; `max_sessions` returns to 1. Run records sit outside the tree and nothing else reads them. No worktree
is removed by the revert. Long-lived seats are unchanged until C5.

**Open items 1-6:** 1 → section 5; 2 → section 2 status rules (questions come from `headless report`, not `run_status`); 3 →
sections 2 and 3; 4, 5 → the real run; 6 → after merge, in C4.

| AC | Where | Note |
|---|---|---|
| AC1 spike, four cases recorded | done (investigation.md) | |
| AC2 resumed phase gets its role card | **changes** | Resume is dropped by 7881373782, so no resumed phase exists. The spike showed the card on `-p` and on `-p --resume`. The planner decides what AC2 becomes; not reworded here. |
| AC3 killed → died, silent → stalled | PR1 | |
| AC4 `--end` refuses unless four checks pass | PR2 | so the ticket closes after PR2, not PR1 |
| AC5 tests | PR1 | "resume role resolution" drops with AC2 (same decision); the rest listed above |
