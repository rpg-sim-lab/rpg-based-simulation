---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE
artifact_type: plan
tags: [ai, governance, delivery]
---

# C1 build plan v2: fresh disposable headless workers

agent-working-implementer-u24, 2026-12-23. v1 f01ccd7de; review v1 NEEDS_CHANGES (items A-I, mapped in section 8). Evidence:
**inspected** unless marked **executed** (step 0 spike, investigation.md) or **unverified** (the real run checks it).

Inputs: ticket; investigation.md; epic plan 19902700f 1.1-1.6; owner #1093 7881373782, 7881864527, 7933612626.

## 1. What 7881373782 changes against 19902700f

| Section | Verdict |
|---|---|
| 1.1 Identity | Kept: roster slot, `--name` = slot, per-ticket worktree, ticket in run state. Changed: a slot is held only while one worker runs. |
| 1.2 Supervisor | Kept: detached `setsid` supervisor, record before the child, timeout + budget cap, stream-json, `wait`. Changed: one worker = one bounded step; the supervisor closes the run and frees slot and lease. Dropped: phase resume. |
| 1.3 Permissions | Kept: `--permission-mode auto --permission-prompts none`, never bypass; denial = `blocked`. Deny rules needed (executed: auto mode ran a `curl`). |
| 1.4 Run state | Changed: one record per worker run. `run_status.py` not built (C2 has `status_lines.py`). Resume re-binding dropped. |
| 1.5 Start pack | Kept: capped pack, path in the prompt, measured. Dropped: `--resume` and "resume within 1 h" (executed: same cost as fresh). |
| 1.6 Parallelism | Kept: per role slots, 3 headless runs per host, measurement lanes serial. |

No interactive fallback mode (executed: none of the four cases waited). `--stop` is exceptional; `--end` only removes a worktree.

## 2. Run record

**Location** `<git-common-dir>/session-roles/_runs/<ticket_id>/<run_id>/`: `run.json`, `stream.jsonl`, `report.json`, `pack.md`.
`seat_status._run_tickets` already reads `_runs/**/*.json` for `seat` and `ticket_id`; no second store.

**Schema** `RunRecord` (`v: 1`): `run_id, ticket_id, seat, role, phase, step, planner, host_lead, session_id, worktree, branch,
base_sha`; `supervisor, child` (`state.ProcessId`), `child_pgid, started_at, deadline_at, max_budget_usd, stop_requested`;
`status, ended_at, rc, denials[] (tool, command, reason, owner_sentence), peak_context_tokens, cost_usd`; `reported_status,
head_sha, changed_files[], commands[], evidence[], question, question_for, open_questions[], next_step_safe, waiting_job`.

**Open and closed.** A run is **open while `ended_at` is null**; only open runs are reconciled and count for claims. Slot and lease
are freed only when the supervisor and every process in the child's group are dead. Status names never decide this.

**One lock** `_runs/.claim.lock` (`state._locked`) covers every claim and every `run.json` write.

**Writers:** the supervisor; reconcile and `stop` only when the rules allow. The worker writes only `report.json`, through
`headless report` (a CLI).

**Status:** `running`, then `ok, question, waiting_host, blocked, failed, stalled, died, stopped`. Final, first match:
`stop_requested` → `stopped`; any denial → `blocked`; deadline passed with no `result` event or rc 124 → `stalled`
(`timed_out`); no `result` event → `died` when nobody saw the rc, else `failed`; error result → `failed`; else the report's status;
no report → `failed`. `reported_status` keeps what the worker said, whatever the final status.

**Child output** goes straight to `stream.jsonl` (the file is the child's stdout, no pipe), so a killed supervisor does not break
the worker.

**Reconcile** (`runs`, `wait`, and inside the claim; open runs only):
- supervisor and child group dead: finalise from `stream.jsonl` and `report.json` with the rules above (a finished step is `ok`,
  not `died`); rc unknown. Set `ended_at`, release.
- supervisor dead, child alive: stays open, `status` unchanged, output says `orphaned`; `stop` or the child's own exit ends it.
  Reconcile never kills. `timeout` still enforces the deadline.
- quiet stream > 20 min with a live child (above the 10 min Bash maximum): `status: stalled`, `ended_at` null. New output sets it
  back to `running`.

**`wait` exit codes:** 0 ended `ok`; 1 ended otherwise; 2 no such run; 3 open but `stalled` (returns at once so the planner
looks); `wait --through-quiet` waits for the end only.

**Claim** (inside the one lock): reconcile; refuse an open run for the ticket or the worktree; refuse at 3 open runs on the host;
pick the highest free slot of the role, never slot 1 (free = no open run and instance not live); refuse a lease held by another
role; write `run.json`. Limit: an interactive launch does not read run records.

**Release, own only:** new `state.release_own_lease(root, worktree, role, session_id)` (unlinks under the lease lock only when
role and session match) and `state.release_own(root, role, session_id)` for the instance (under a role-dir lock that
`record_start` also takes). `release_lease` and `release` stay as they are. Test: another session's lease and instance survive.

**Reused:** `state.state_root`, `process_identity`, `is_live`, `write_bound_worktree`, `take_lease` (via the SessionStart hook),
`_atomic_write`, `_locked`; `status_lines.post` (add `stopped` to `status_schema.STATES`); `seat_status` unchanged; `launch.py`
`resolve_target`, `agent_definition`, `build_command`, `bootstrap_worktree`, `ensure_worktree`, `preflight`.
**C3:** the worker asks with `host_ask.sh` under `SEAT=<slot>`; it cannot approve (`approve._planner_path_checks` refuses a
non-planner). It waits with `host_wait.sh <id> 1200`; on rc 3 it reports `waiting_host` with the id and exits.

**Status lines at the end:** one to the planner (`question` uses `requires_action`). A `blocked` run also posts to the **host
lead** (`lead-planner-u24`; `lead-planner` on ubuntu): summary within 280 chars = ticket, the action, the refusal, and `Owner
types: I approve <command> for <ticket>`; the full command and sentence are in `run.json`, named in `evidence`.
Denials come from the stream's `permission_denied` events and the result's `permission_denials` (executed for an ask-list
command; for a deny rule **unverified**).

**Child environment:** set `SESSION_ROLE=<slot>` and `SEAT=<slot>`; remove every `CLAUDE*` variable, `AI_AGENT` and the inherited
`SESSION_ROLE`/`SEAT` (the planner's session id, messaging socket and token must not reach the worker); keep the rest, including
`HOST_QUEUE_ROOT` and `ANTHROPIC_*`. `--session-id` is a new uuid. Tested on the built environment.

**Lifecycle:** created at claim; closed by the supervisor or reconcile; `stream.jsonl` pruned later (child ticket), records kept.

## 3. Limits, start pack

`registries/headless/limits.yaml` (data, not constants). Estimates, not measured:

| phase | timeout | budget USD |
|---|---|---|
| plan | 30 min | 5 |
| build | 90 min | 15 |
| fix | 45 min | 8 |
| measure-read | 20 min | 3 |

`start` may lower or raise them per run (`--timeout`, `--budget`). **Start pack cap 20k tokens** (counted as characters / 4), in
order: ticket, plan.md, step text and worker rules, run summary, rulings file, test_plan.md. Over the cap, later items are cut
and named in the pack; ticket + plan alone over it = refused. `build` is refused without plan.md.

**Worker rules** (in the pack, not the role cards, which long-lived seats share until C5): one step; no /clear, no restating; a
denied call means report `blocked`, never work around; no pytest outside the queue or rpg_light; commit locally, never push or
open a PR (the planner pushes the exact sha and opens it); report, then exit.

## 4. PR1 and after

**PR1 closes this ticket:** `headless_cli start | report | wait | runs | stop`; record, claim, reconcile, release; status lines;
start pack; `max_sessions: 3` for `agent-working-implementer-u24` only (it is 2 on main and both slots are live); regenerated
cards checked with `generate_agents.py --check`, launch and twin tests run.
**Child ticket (the planner files it):** AC4 `--end`, the authority entry, planner SessionStart line naming open runs, log
pruning, `lifetime`/`phases` roster fields, more worker slots and other domains, SessionStart trims and `--strict-mcp-config`,
designer subscriber line. **C5:** function cards, `lifetime` flip, retiring long-lived implementers (retirement contract
7884291197).

**Real run (I do not start it; the planner does, from its own Bash tool**, not as a queue job: surviving that tool call and a
/clear is what it proves). One small aw ticket. Needs: the owner answer on section 6; MemAvailable about 2.5 GB free (estimate;
claude's memory was not measured, measure it here; a worker's tests add rpg_light 1 GB); up to the phase timeout. It checks:
role card (AC2), denial event for a deny rule, MCP elicitation and a blocking hook (open item 5), pack size (item 4).

## 5. Failure cases

| Case | Behaviour |
|---|---|
| Supervisor killed | Child keeps writing; reconcile finalises when its group is gone, else `orphaned` until `stop`. |
| Planner /clear mid-run | Supervisor unaffected; `runs` shows it, planner starts `wait` again. |
| Denied call | `blocked`; lines to planner and host lead; the worker's report kept. |
| Timeout | `stalled` + `timed_out`; uncommitted work stays, listed in `changed_files`. |
| Two starts (same ticket, worktree or slot; or a 4th) | One lock: the second is refused. No queueing. |
| `stop` | Sets `stop_requested`, signals the child group only when the child identity matches (no reused pid). |
| Budget or API error | `failed`. |
| Dirty worktree from a failed step | The next pack says so; nothing is reset or deleted. |
| `--end` on a dirty or unmerged tree (child ticket) | Refuses unless run closed, PR merged, `git status --porcelain` empty, branch merged; never `--force`. |

## 6. Owner bundle (list and text only; nothing applied or tried on live settings)

1. `registries/headless/agent-working-implementer-u24.json`, passed with `--settings`:

   The final deny list is in section 9 (it replaces the 26-rule draft that stood here).

   A deny pattern is a **guard, not a boundary**: a shell can reach the same command another way (`git -C . push`, a script).
   The path pattern syntax is **unverified**; the real run tries one denied call of each kind that is safe to try.
2. The planner being allowed to run `headless_cli start` (it spawns an unattended agent; auto mode may refuse). Untested.
3. Child ticket: the D4 entry in `session_authority.yaml`. No CLAUDE.md or `.claude/settings.json` change in C1.

The build does not wait for the answer; the real run does.

## 7. Files, tests, revert, acceptance criteria

**Files:** new `tools/sessions/headless_runs.py`, `headless_supervisor.py`, `headless_cli.py`; edited `state.py` (two own-release
functions, role-dir lock), `launch.py` (`-p` command build), `status_schema.py`, `registries/session_roles.yaml` + cards,
`registries/headless/` (two files), `docs/guides/cross_session_messages.md`; tests.

**Tests** (`tests/tools/test_session_headless_*.py`, tmp state root, fake `claude` script): command and environment build;
claim refusals (ticket, slot, worktree, host cap, two concurrent starts); own-only release; status table; denial and result
parsing from trimmed spike streams; reconcile (dead with a result → `ok`, dead without → `died`, orphaned stays open, quiet →
`stalled` and back); `wait` codes; stop identity check; build refused without plan; pack cap; lead line on `blocked`.

**Revert:** revert PR1; `max_sessions` back to 2; records outside the tree are read by nothing else; no worktree removed.

| AC | Where |
|---|---|
| AC1 four spike cases recorded | done |
| AC2 → "a worker started by `headless start` gets its role card, shown on the real run" (planner, #1093 7881373782 drops resume) | PR1 real run |
| AC3 killed → `died`, silent → `stalled` | PR1 |
| AC4 `--end` | moves to the child ticket |
| AC5 tests, without "resume role resolution" | PR1 |

## 8. Review v1 items

- **A** one claim lock for ticket, slot, worktree, host cap: §2 One lock, Claim.
- **B** open = `ended_at` null; quiet run and `wait` codes: §2 Open and closed, Reconcile, `wait`.
- **C** child stdout to `stream.jsonl`, finalise from the file: §2 Child output, Reconcile.
- **D** `max_sessions` 3, cards and count tests: §4.
- **E** `release_own_lease`, `release_own`, with their test: §2 Release.
- **F** real run by the planner from its Bash tool, host needs: §4 Real run.
- **G** blocked line to planner and lead with the owner's sentence, report kept: §2 Status lines.
- **H** set and removed variables, tested: §2 Child environment.
- **I** timeouts, budgets, 20k pack: §3.

## 9. Binding amendments (planner review of v2; these override sections 1-8)

**Before code**
- **M1** "Alive" and "whom to signal" = every process whose `/proc/<pid>/environ` holds `HEADLESS_RUN_ID=<run_id>`, not the process
  group (Claude's Bash tool starts each command in its own session). Re-check the marker just before each signal. `timeout -k`.
  Check that `rpg_light.sh` passes the variable on; say what a command that loses it means. `child_pgid` is dropped.
- **M2** The supervisor makes the claim, with its own identity in the first write, and reports the result to `start`. Before it
  spawns the worker it re-reads the record under the lock and aborts if `ended_at` or `stop_requested` is set.
- **M3** Every write re-reads `run.json` under the lock and changes only its own fields. Only outer functions lock; claim calls an
  unlocked reconcile.
- **M4** Slot 2 and up never take a writer lease (`session_start_hook.bind`): no `release_own_lease`, no `release_own`, no
  `state.py` edit. Keep the refusal when another role holds the lease. The run record guards the worktree.

**While building**
1. A hit on our own deny list: recorded in `denials`, counted in the planner's line; the run keeps the worker's own status; no
   owner sentence. Any other refusal (classifier or ask list) is `blocked`, with the lines to planner and host lead
   (#1093 7933612626).
2. Status lines: strip newlines, cut to the limit, keep `notified_at`; reconcile posts a missing one.
3. `host_wait` in rounds of about 540 s.
4. `seat_status` shows open runs only.
5. `start` on a worktree behind origin/main: refuse and name the sync step; never `--allow-stale` by itself.
6. Supervisor: stdin from `/dev/null`, its own log; the worker's stderr in its own file.
7. `--strict-mcp-config` with knowledge-search only is in PR1 (it leaves the child-ticket list); SendMessage is denied.
8. The settings file is read from a git ref (default `origin/main`; an explicit ref for the trial run) into the run folder, never
   from the worker's tree.
9. `wait --through-quiet` may move to the child ticket. `stop` and the quiet status stay (AC3).
10. Added tests: a tool process that outlives claude; reconcile between claim and spawn; supervisor killed right after spawn;
    stop before spawn; stop against a supervisor write; a worker that ignores TERM; `timeout` dead with claude alive; a
    multi-line denied command; a crash before the status line; the real SessionStart hook for slot 3.

**Deny list, final text for the owner ask** (`registries/headless/agent-working-implementer-u24.json`; still a guard, not a
boundary; pattern matching **unverified** until the real run). A shell-style match of commit, status, log, `gh pr view/checks`,
`host_ask.sh`, `host_wait.sh` and `headless_cli report` against the Bash rules hits none.

```json
{"permissions": {"deny": [
  "Bash(git push)", "Bash(git push *)", "Bash(git -C * push*)", "Bash(git branch -D *)", "Bash(git branch -d *)",
  "Bash(git update-ref *)", "Bash(git remote *)", "Bash(git config *)", "Bash(git stash *)",
  "Bash(git worktree add *)", "Bash(git worktree remove *)", "Bash(gh pr create *)", "Bash(gh pr merge *)",
  "Bash(gh pr edit *)", "Bash(gh pr comment *)", "Bash(gh pr review *)", "Bash(gh pr close *)", "Bash(gh pr reopen *)",
  "Bash(gh pr ready *)", "Bash(gh issue *)", "Bash(gh workflow *)", "Bash(gh run cancel *)", "Bash(gh run rerun *)",
  "Bash(gh repo *)", "Bash(gh release *)", "Bash(gh api -X *)", "Bash(gh api --method *)", "Bash(gh api * -X *)",
  "Bash(gh api * --method *)", "Bash(gh api * -f *)", "Bash(gh api * -F *)", "Bash(curl *)", "Bash(wget *)",
  "Bash(claude *)", "Bash(python3 -m tools.sessions.headless_cli start *)", "Bash(python3 -m tools.sessions.launch *)",
  "Bash(pkill *)", "Bash(kill *)", "Bash(killall *)", "Bash(rm -r *)", "Bash(rm -rf *)", "Bash(*host_approve.sh*)",
  "Bash(*host_queue.cli approve*)", "WebFetch", "SendMessage", "Edit(**/.claude/settings*.json)", "Edit(**/CLAUDE.md)",
  "Edit(**/registries/session_authority.yaml)", "Edit(**/registries/headless/**)"
]}}
```
