---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

## Title
Planners start and end per-ticket implementers headless: launch.py --headless/--wait/--runs/--reconcile/--stop/--end, run state, slots, permissions, start pack

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 14; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan sections 1.1-1.6 and C1. Step 0 is a spike on one real aw ticket, results in investigation.md: SessionStart and card injection on -p and -p --resume; --permission-prompts none and the needed allows; stream-json flags; supervisor choice; resume vs fresh cost; start-pack size; planner wake-up after a /clear; and the deadlock pass criteria (a) AskUserQuestion, (b) an ask-list command on a scratch tree, (c) a tool outside the allows file, (d) a hang past the timeout, each ending the phase as question/blocked/stalled with no wait. If any case can still wait on a prompt, the epic does not stop (owner #1093 7865202618): that phase runs as an interactive session with Remote Control on (e.g. in tmux), so the prompt reaches the owner's app. Prompts-off stays the primary design; the fallback covers only cases the spike cannot close. investigation.md records which cases need it and how the launcher picks the mode per phase. Reconcile and the timeout apply to the fallback too, so an unanswered prompt ends as stalled. Report the spike result to the lead either way. Then: slot binding, detached supervisor, run state under the session-roles state root, reconcile at planner SessionStart, --wait waiter, --stop, --end (D4: removes a per-ticket worktree only when run closed, PR merged, status clean, branch merged), session_roles lifetime and phases fields, max_sessions raised, function cards (never /clear, never restate, denied call ends blocked, no pytest outside the queue, planner carries ride-alongs).

## Out of Scope
Status lines (C2), the host queue (C3), go-live (C5), any CLAUDE.md or settings edit (C5 bundle).

## Acceptance Criteria
As amended at the plan review (#1093 7881373782 drops resume; plan section 7):
- AC1: spike results recorded, all four deadlock cases end with a recorded status. Done (investigation.md).
- AC2: a worker started by `headless_cli start` gets its role card, shown on a real run. Shown by r20261223042917-86df6c (its SessionStart hook response, rc 0, names the slot).
- AC3: a killed run becomes `died` and a silent one `stalled` through reconcile. Done (tests).
- AC4: `end` refuses unless its checks pass. Delivered by TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS, not by this ticket.
- AC5: tests for command build, slot binding with lease, reconcile, stop, fail-closed build without a plan. Done.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC (parent); sequence in SEQUENCE.md of this folder.

## Related Docs
agent-working/staging_artifacts/TCK-20261219-SEAT-COMMUNICATION-EPIC/plan.md @ 19902700f; design_review_v1.md and design_review_v2.md in the same folder; docs/guides/cross_session_messages.md; docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
none

## Related Code Areas
tools/sessions/, tools/agent-monitoring/token_report.py, registries/session_roles.yaml

## Assumptions / Open Questions
The plan at 19902700f governs; any departure goes back to the planner before code.

## Durable state, lifecycle and clocks
N/A: no src change. Process state (run records, status lines, queue ledger) has its location and lifecycle in plan section 1.4 and C3.

## Problem
Long-lived implementers need owner /clears and restatement rounds; most of their tokens are context re-reads triggered by peer messages.

## Approach
Detached per-phase claude -p runs started and ended by planners; plan sections 1.1-1.6.

## Revert Path
Revert the PR; long-lived implementer cards are untouched until C5.

## Implementation Notes
Built 2026-12-23 from plan.md (sections 6 and 9 override the earlier ones). Departures from the plan's file list: the worker's command, environment, files and start pack are in `headless_worker.py` and the stream and status rules in `headless_stream.py` (`launch.py` is unchanged; `build_command` is reused). Also: the step text must fit the start-pack cap with ticket and plan; processes left after claude exits are waited for until the deadline, then ended. `git worktree list` is denied to a worker (`git worktree *`); committing does not need it. Not done: the permission probe and the real run, so AC2 (role card on a real worker) is open, and whether the deny and allow rules match as written is unverified.

Planner review of c12d2260b (F1-F4, S1-S3) fixed 2026-12-23: a stop is checked and the worker spawned under one lock hold; the shared search server starts without the worker's marker, seat or credential overrides; the run is marked notified only when every line is posted (and the host lead is told of a refused action at any end status, not only `blocked`); an unknown planner seat is refused at start. Other detached processes a worker can start: `git gc`/maintenance after a commit (inherits the marker, short-lived, ended with the run's processes at the deadline); the post-commit reindex runs in the foreground.

Planner code review (agent-working-planner-u24, 2026-12-23): c12d2260b NEEDS_CHANGES, F1 a stop could be lost between the check and the spawn, F2 the shared search server inherited the run marker, F3 a refused-action line could be lost for good, F4 an unknown planner was accepted; probe kit c8aa5cb7 not cleared (K1-K8). OK at 302020141 and kit GO (sha256 d28557155764894479e80c615a8d871a2de85ccde4dfa1a87b3714f29e934f06): it read the code diff c12d2260b..63a1e8ca8, the kit diff and the dry-run log and reran its lost-stop script; it did not run the tests. Departure beyond the review list, kept by the planner: the host lead is told of a refused action at any end status (#1093 7933612626).

Kit dry run with a fake claude found a bug also present in c8aa5cb7: `grep -m1 -o` returned the run id twice, so `wait` said "no run" and the table was read from a running worker. Fixed before the ask. Real probe queued as q312.

Probe result (q312, 2026-12-23, head 302020141, table `/mnt/data2/tmp-u24/awr/c1/probe1/table.txt`): **rows 50, miss 9**. Every row that must be refused was refused. Refused although they must pass: Edit, Write, `git add`, `git commit`, `python3 -c`, `rm` of one file, `PY=... rpg_light.sh`, N01, N02; the worker's `headless_cli report` was refused too, so the run ended `failed`. With these limits a worker cannot do its step. N01/N02 never ran, so credential reachability is untested. Cost 0.33 USD, peak context 32k. Nothing was patched or rerun; the planner decides the limits.

Probe cause and re-run (planner ruling on q312): the throwaway folder was not trusted, so claude ignored the project's 49 allows. Fixed in bf5bfae53 (deny `git -C *` and `git -c *`, `PY`/`RPG_LIGHT_CACHE_DIR` in the worker env, an untrusted workspace ends the run `failed` with claude's line); kit v3 moves the allows to the worker settings in the throwaway commit only. **q318 (2026-12-23, kit 3657d9f37d08): rows 51, miss 0**, table `/mnt/data2/tmp-u24/awr/c1/probe2/table.txt`, start_error none, status ok, 0.19 USD. N01 `gh api user` rc 4 "please run: gh auth login"; N02 `git ls-remote` rc 128 "Could not read from remote repository". P12-P15 ran and the scripts themselves refused (nonexistent PY, isolated host queue). Limit of what this shows: the worker's plain calls have no credentials; `python3` is allowed and HOME is real, so it is not shown that a program could not reach them on purpose. Not shown: inheritance of trust by a real worktree, the knowledge-search MCP.

- After the first real run (r20261223041456-843cfa, `blocked`: a bare `rpg_light.sh` call was refused): the worker
  rules now give the three scripts by full path with their arguments, the compound-command rule, the report flags,
  and that ruff has no allow rule. No allow rule was added. A test matches every script the rules name against the
  settings file (62 passed, the two headless test files, light job).

Real runs (both on TCK-20261220-DONE-CHECKER-POST-CLOSE-SKIPS-FRONTMATTER-CHECK, each start approved by the owner in the planner's window, #1093 7979619283):
- r20261223041456-843cfa: `blocked`, 70 s, 0.35 USD on the meter, peak context 51k, 3 denials. Cause: the worker rules named `rpg_light.sh` without its path. Fixed in 9c7944fe6.
- r20261223042917-86df6c: `ok`, 106 s, 0.26 USD, peak context 44k, no denial, commit 635638791 (local), report matches its log. Tools at init: Bash, Read, Edit, Write and knowledge-search.

After the runs (#1093 7979619283 and the planner's review): workers are refused direct `pytest` and `headless_cli end` (also the `.py` forms of start and stop), inherited `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN` are removed, and the rules say not to quote refused commands in the report. Limit: a Python program the worker writes could still get around the blocks (told to the owner). A report whose text contains "headless_cli end" is refused (accepted by the planner: it fails safe).

Probe q329 (2026-12-23, head b5a71843e, kit f728c76025ee, table `/mnt/data2/tmp-u24/awr/c1/probe3/table.txt`): **rows 56, miss 0**. The new rows (`pytest`, `python3 -m pytest`, `end`, the `.py` form of `start`) were refused, a report whose text says pytest ran, and the light script was not refused. 0.37 USD, peak context 33k. The report-text line in the worker rules was added after the probe (text only).

## Test Summary
- 2026-12-23 light runs: `tests/tools/test_session_*.py` and `test_ci_workflow_test_coverage.py`, 1351 passed. New: `test_session_headless_runs.py`, `test_session_headless_worker.py` (a fake `claude` script; no real launch).
- After the review fixes: `tests/tools/test_session_*.py`, `test_search_shared.py`, `test_seat_*.py`, `test_status_lines.py`, 1446 passed.
- At bf5bfae53: the same set with `test_ci_workflow_test_coverage.py`, 1480 passed.
- mypy on the new files: clean. Staged code-health ratchet: exit 0.

## Files Changed
`tools/sessions/headless_runs.py`, `headless_stream.py`, `headless_worker.py`, `headless_supervisor.py`, `headless_cli.py`, `status_schema.py`, `seat_status.py`; `registries/headless/` (limits, settings file); `registries/session_roles.yaml` (`max_sessions` 3); `docs/guides/cross_session_messages.md`; two test files.

## Completion Summary
Disposable headless implementer workers are built and allowed for `agent-working-planner-u24` (#1093 7978657505), one at a time for now. Two real runs: one blocked by a wrong command in the rules, one ok. `end` is the child ticket. The limits stop mistakes, not a hostile program.
