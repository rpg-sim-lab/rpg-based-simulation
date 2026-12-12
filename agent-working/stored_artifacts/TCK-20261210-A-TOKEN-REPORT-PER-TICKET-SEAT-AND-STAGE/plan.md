---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE

One module, `tools/agent-monitoring/token_report.py`, stdlib only, read-only (writes to stdout only).

## Data model
1. `scan(root, since, until)`: stream each file (walk reused from `real_token_usage`, mtime used only as a
   lower-bound skip). Keep per turn: seat, subagent flag, trigger, tool names, stage, ticket/PR/branch
   references; per message id (once, across all files): timestamp, four usage fields, `gitBranch`, turn.
   Text is matched for references inside the scan and then dropped; it is never stored on a record.
2. Turn: opens at a user row with `turnOrigin` (fallback `origin.kind`, then the trace's text tags).
   Rows with neither keep the current turn. A `queued_command` adds its references to the running turn and
   does not change the trigger. Trigger: peer->peer_message, human->user, task_notification->bg_task,
   scheduled/system->system.
3. Seat: the file's last `agentName`/`customTitle`; a subagent counts to its parent session's seat, and the
   subagent share is printed. No name: first 8 characters of the session id.

## Attribution
4. Relay turn: trigger is peer_message and every tool used is a message tool (SendMessage, ListAgents,
   ReadNotifications, ToolSearch) or none. Tool names are read from all lines of a message.
5. Stage (printed as a heuristic): relay first; else the turn's last tool call that signals a stage: edit under
   src/, tools/, tests/ -> implement; pytest/ruff/mypy -> test; git commit/push, pr_render,
   record_hand_orchestrated_closure -> close; gh pr view/diff, record_review -> review; edit of a ticket,
   staging artifact or docs/plans -> plan. Only a turn with no tool signal takes its last S-step mention
   (`S9` -> test, `S10` -> close), labelled `(mention only)`; else unstaged. A Bash call signals only when the program runs (matched where a
   command starts): `grep pytest` or `pgrep -f pytest` is not a test. Over all transcripts on 2026-12-12, 2301 of 4237 Bash calls that
   named one matched as a run.
6. PR: (a) message `gitBranch` equals a selected PR's head branch and its time is at or before the merge;
   else (b) the turn names the PR (`#N`, `PR N`, `pull/N`), its head branch, or a ticket id of that PR
   (ids from the PR's `tickets/done/` files and body). Several PRs named: the tokens are split evenly, so PR
   rows never sum to more than the total. The unattributed share is printed.
7. PR metadata: one `gh pr list --state merged --json number,additions,deletions,headRefName,createdAt,
   mergedAt,body,files`; `--pr-data FILE` supplies the same JSON for tests and offline use. If `gh` fails,
   totals still print and the PR table says unavailable.

## Output
8. Header: window, message count, and the same totals counted per transcript line, as a ratio (AC2).
   Tables: per seat; per trigger; per stage; per merged PR (tokens by seat, four token fields, lines =
   additions+deletions, tokens per line, relay share) with medians; implementer vs coordination share;
   top 10 turn kinds (seat, trigger, stage) by tokens.
9. CLI: `--days N` (default 7; window for totals and for which merged PRs are listed; a PR row counts its
   messages back to one day before the PR was opened), `--prs N...`, `--until ISO`, `--root`, `--pr-data`.

## Docs and rides
`docs/agent-monitoring/README.md`: one short section (what it measures, the heuristics, this-host-only).
`docs/guides/cross_session_messages.md` (#1093 wording) rides this PR.

## Scope guard
No change to `real_token_usage.py`, `generate_retro.py`, any seat's behaviour, or any hook.

## Changes after approval (accepted by the planner, 2026-12-12)
- R1: a PR row counts every message attributed to it in any transcript present, with no lower time bound;
  the output says PR rows are not a subset of the window total and prints the oldest transcript timestamp.
  Replaces the "one day before the PR was opened" bound in step 9.
- R2: a PR's ticket ids come from its `tickets/done/` files only, not its body (step 6).
- R3: `gh pr list` has an explicit limit (500) and the output says when it is hit.
- The list query does not ask for `files` (with it, it failed: every time at 500, sometimes at 200); files
  come from one `gh pr view` per listed PR (step 7).
- The unattributed share is of the window's tokens, not of all history.
- Stage: tool calls decide, S-steps only as fallback (step 5). Measured before the change: 1757M of the
  2070M tokens staged "test" over 7 days came from an S9 mention.

## Open questions for the planner (default in brackets)
- Q1 (answered: see the change above). Stage: bare phase words (plan, test, close) appear in most turns, so step 5 uses S-steps plus tool
  signals in place of "phase words". [as step 5]
- Q2. Several PRs named in one turn. [split evenly]
- Q3. The `real_token_usage.py` tool-block defect. [separate follow-up ticket, not this PR]
- Q4. PR lines include monitoring shard rows, which lowers tokens per line. [keep gh's totals, as the ticket
  says, and print the caveat]

## Acceptance criteria map
AC1 and AC3: tests in test_plan.md. AC2: run the trace and the tool back to back, compare, record the figures
in the ticket. AC4: new test file, ruff, mypy_gate with a fresh cache and asserted versions, on a host slot.
