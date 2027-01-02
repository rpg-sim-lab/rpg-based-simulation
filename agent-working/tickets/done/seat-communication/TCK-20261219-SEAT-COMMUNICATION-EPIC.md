---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMUNICATION-EPIC
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMUNICATION-EPIC

## Title
Agent-working process optimization (re-scoped 12-20, owner #1093 7884003786): seat communication change: short-lived implementers started and ended by planners, status-file lines for fyi/ack, a host lock tool, and before/after metrics

## Status
DONE

## Tier
epic

## Type
refactor

## Priority
P1

## Epic Status
**Closed on 2027-01-02. Every child ticket is closed. Criterion AC2 is not met; the owner decided to close the epic that way (rpg-private#2 8305502236).**

| Criterion | Result | Evidence |
|---|---|---|
| AC1 | met | 67 worker runs on u24 ended with "ok"; planners start and end workers themselves. The merge stays the owner's |
| AC2 | NOT met | messages that open with "fyi" or "ack", sent by u24 seats: 50 on 12-28, 20 on 12-29, 12 on 12-30, 17 on 12-31, 113 on 01-01, 51 on 01-02 (day not over). What fell is the share of turns that another seat starts: planners, designers and lead 75% to 54%, implementers 67% to 42% |
| AC3 | met | 0 messages with a host "GO" since 12-28; the queue file holds start, end and rc of each job |
| AC4 | met | agent-working/agent-monitoring/reports/seat-comms-after-2026-12-29.md. It credits no saving to a single change |
| AC5 | met | plan at 19902700f, section 6, lists each step of the owner as removed, kept or to be decided |

Closed last: MONITORING-STORE-CHECKS-AFTER-THE-SWITCH, SEAT-COMMS-GO-LIVE, and the earlier child CONTEXT-LAYERING-CLAUDE-MD. FOUR-TEST-GUARDS moved to the todo folder; it is on hold.

Earlier state, updated 2026-12-24 by agent-working-planner-u24 (kept by the planner; read by the owner index, W7).
Epic doc: https://claude.ai/artifact/BkkV36kd3QPgWPA4serYRf (lead-kept detailed record, owner #1093 7884338970).
The epic goes first on u24 until it closes (#1093 7978533475).

Merged:
- C1 disposable workers: #1243, #1247 (`end`), #1252 (start without a yes each time, #1093 7984123846). Two real runs on 2026-12-23; the first real ticket is still to come.
- C2 status lines and seat status: #1218, #1220.
- C3 host queue: #1184, #1202 (live since 2026-12-21T18:51Z), #1208 (v6: short lane, cancel, per-host run rule), #1228, #1245 (light tests outside the queue), #1263 (simulation steps cannot pass as plain jobs).
- C4 token report: #1242.
- Start context and advisories: #1216 (startup inventory), #1217 (advisories once), #1219 (weekly files per branch).
- Retired or replaced steps: R8 #1229, R10 #1236, R11 #1221, R15 #1244, R16 #1191; preflight allowlist after #1238.
- R7 step 1 and its readers: #1231, #1253, #1254.
- Compaction window: #1222, #1224, #1248 (testing seats, kept by #1093 7982978801), #1256 (three ubuntu implementers).

Still open before the close:
1. DONE: host queue hotfix, #1263 (e8bf18a14), live on u24 since 2026-12-24T04:23:03Z.
2. Patch 1, the CLAUDE.md and settings wording (TCK-20261220-CLAUDE-MD-RETIRE-WORDING): approved by the owner, #1093 8027069404. DONE, #1293 (b45612115).
3. R7 step 2, the store switch (TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY) with patch 2: approved in the same decision. The two-host comparison ended on 12-24 with no unexplained row. The live check that `rm` on the store asks first passed on 12-24. DONE, #1309 (48bcada27).
4. TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH: real rows in the store on both hosts, and the W52 week close from the store, from 12-28.
The after-report no longer blocks the close (8027069404); its dry run is done.
Expected close: 12-28 or 12-29.

What the after-report can say about C1: that workers start, stop and end cleanly, not what they save. Only the two runs of 12-23 fall inside the epic; the five-ticket trial starts after the close and measures the saving on its own (#1093 7983694718). The other pieces are compared with an overlap caveat (the RPG long-run trial and the epic-first rule fall in the same days).

Moved out of the epic on 2026-12-24, as normal tickets in the todo folder: R12 (TCK-20261224-SEARCH-FIRST-RULE-EXEMPTS-A-KNOWN-FILE), R13 (TCK-20261221-ONE-HOME-PER-RULE), R14 (TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE), W7 (TCK-20261220-OWNER-INDEX-GENERATED-READ-MODEL), TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD, TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT, TCK-20261220-CONTEXT-LAYERING-CLAUDE-MD.

## Owner Decisions Pending
- After the epic closes: the worker trial's Think and Check steps (asked once by the lead).
- Decided: ask 2, both patches and the faster close, #1093 8027069404; bundle 1 #1093 7884061139; retire rows R4, R7 to R11, and R12 in principle, #1093 7884291197; host queue go-live #1093 7921008571; workers #1093 7978657505, 7983694718, 7984123846.

## Request Summary
Owner decision #1093 7864997584 (2026-12-19), with the hard requirement in #1093 7865004854, both logged by lead-planner-u24 and fetched by agent-working-planner-u24:
1. rpg lanes A/B, testing-implementer and agent-working-implementer start fresh per ticket and end at the PR. Continuity lives in the ticket, plan and note files, with no /clear and no restatement cycle. Planners, rpg-designer and the lead stay long-lived.
2. fyi and ack become status-file lines, read at the next stop. Only blocking questions and findings are sent as messages.
3. The host slot becomes a lock or queue tool.
4. Go-live comes after lane B people-taboo and lane A item 2 PR1 merge. AMENDED by owner #1093 7879876328: go-live is not gated on RPG work; C2 and C3 go live as soon as each is merged; an implementer mid-ticket at a cut finishes that ticket in its session, and every new ticket after the cut starts the new way.
5. Measure before and after from the cut (per piece, from each piece's go-live date, owner #1093 7879876328): tokens per PR, tokens per changed line, PRs per day, and the share of turns triggered by a peer.
Hard requirement: no routine owner actions. Planners start and end the implementers themselves. The owner touches only src merges, design direction, one approval of the plan, and one approval of any CLAUDE.md or settings diff.

## Scope
RE-SCOPE 2026-12-20 (owner #1093 7884003786, D1-D6): this epic now carries the agent-working process optimization plan (WS1-WS6) with C1-C5. WS0 review agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md: WS3 = C2, WS4 = C3/C3b/C3c (+ withdraw, logged --before), WS5 = C4 (+ hook/poll/peer-turn/reset counters). New children: TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK (owner item), -HOOK-ADVISORIES-ONCE-PER-VALUE, -CONTEXT-STARTUP-INVENTORY, -SESSION-START-OUTPUT-ACTIONABLE-ONLY, -CONTEXT-LAYERING-CLAUDE-MD (owner diff), -PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT (owner host policy), -BRANCH-WRITE-SET-OVERLAP-REPORT. Owner touch only for D1-reserved items.

The plan (`agent-working/staging_artifacts/TCK-20261219-SEAT-COMMUNICATION-EPIC/plan.md`) defines child tickets C1-C6. They are filed after the owner approves the plan.

## Out of Scope
- Planner, designer and lead seat lifetimes, which stay long-lived. The planner /clear question is listed as an owner decision in the plan.
- Any src/ change.
- The ubuntu host's seats, which belong to the ubuntu lead. The tools are host-neutral, so the ubuntu lead can adopt them.

## Acceptance Criteria
- AC1: An implementer ticket runs from dispatch to PR with no owner action: launch, plan round-trip, code, close and end are all done by its planner.
- AC2: No fyi/ack cross-session messages after go-live, as measured by token_report's peer-trigger table. Blocking questions and findings are still sent.
- AC3: Host jobs on u24desktop go through the lock tool. No "slot GO" messages, and the ledger shows each job's start, end and rc.
- AC4: The before/after report is published from the cut, with the four metrics.
- AC5: Every current owner touch is listed, each with removed / kept / owner-decision.

## Related Tickets
TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE (rows written outside the seat's tree; short-lived seats run in their own worktree)

## Related Docs
docs/guides/cross_session_messages.md, docs/guides/agent_session_reset_boundaries.md, docs/guidelines/session_roles/, registries/session_roles.yaml, registries/session_authority.yaml, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
none

## Related Code Areas
tools/sessions/launch.py, tools/sessions/session_start_hook.py, tools/sessions/state.py, tools/sessions/generate_agents.py, tools/agent-monitoring/token_report.py, tools/handover_home.py

## Assumptions / Open Questions
See the plan, section "Owner decisions".

## Durable state, lifecycle and clocks
N/A: no src change. The new files are process state: run records, the status file and the host-lock ledger.

## Problem
Token report, two 6-day windows: 78-90% of seat turns are started by a peer message, and about 98% of tokens are context re-reads. Long-lived implementers re-read large contexts on every relayed fyi/ack and every slot message, and each reset costs an owner /clear plus a restatement round.

## Approach
Plan v1 in staging_artifacts.

## Revert Path
Each child ticket reverts on its own. Go-live is one switch (C5), and switching back restores the long-lived implementer cards.

## Implementation Notes
- Deletes 2026-12-23, decided by agent-working-planner-u24 (#1045 7580614369): 206 pytest temp folders of finished agent-working runs under /mnt/data2/tmp-u24, 7146 MB, no open process, result files kept. List with sizes: main checkout `.claude/handover/drafts/disk-deleted-aw-pytest-basetemps-2026-12-23.tsv`.

### Retire list (owner #1093 7884063169: point, reference, rollback)
"Mine" = autonomous under D1. "OWNER" = touches CLAUDE.md, settings, gate or host policy, so it goes in one bundle via the lead. Each item becomes a child ticket when its replacement exists; nothing is removed before its replacement is proven.

| # | Retire / merge | Point (what it costs) | Reference / evidence | Replacement | Rollback | Who |
|---|---|---|---|---|---|---|
| R1 | Inline context-search hooks (Bash + Agent) | Reminder on every grep/find even after search_docs: 3,118 per week | brief; settings.json; TCK-20261008 hook never wired | narrowed hook (B0) | restore the 2 entries | APPROVED 7884061139 |
| R2 | Repeating PostToolUse advisories | disk/close-week/seat-notes lines on every tool call, 10+ per session each | this session's transcript | once per value (B1) | revert B1 | Mine |
| R3 | Handover note pasted whole at SessionStart | ~10 KB per start, read again anyway | session_start output 10.7 KB 12-20 | path + NOW section (B2) | revert B2 | Mine |
| R4 | Post-/clear restatement ritual + implementer handover notes (8k cap, Reconciled line, trim cycles, /clear ask chain planner->lead->owner) | a planner turn + note trim + lead check + owner touch per implementer reset; 12-20 impl /clear held on a 9,732-char note | owner 7881373782 (2) disposable workers; 7 HANDOVER/SEAT-NOTE tickets | C1: ticket + plan + run record are the state; worker exits | keep the cards' old text in git | OWNER (C1/C5 wording) |
| R5 | Per-run host GO messages to rpg-planner | one ask + one GO + one ENDED message per kit, plus waits | q130-q133 on 12-20; owner 7880739749 (written priority, rpg-planner decides exceptions only) | C3 queue: approve by policy; logged --before/withdraw for exceptions; B5 allowlist | v5 manual approve stays available | already approved 7880739749; C3 go-live |
| R6 | fyi/ack/status messages between seats | peer-triggered turns: 91% of planner turns | brief; D2 | C2 status lines + seat_status | messages still allowed | approved D2 / 7865194672 |
| R7 | Monitoring shards committed in git per branch per week + "stage agent-monitoring in every commit" + close-week ritual | 225 shard files in W51 alone; 26 shard/stranded/close-week tickets; #1173 (25.6k stranded rows); a staging rule in every commit | close-week nag lists W44-W50; TCK-20261219 stranded ticket | write monitoring rows to the state root outside the work tree; one weekly fold commit (or a report-only store) | re-enable the git path writer | OWNER (CLAUDE.md hard rule + After Work wording) |
| R8 | working_log.csv hand-appended on every close | 12 WORKING-LOG defect tickets (CRLF, union duplication, row loss, reopen) and a duplicate-guard | done/ ticket list | derive the log from done/ tickets + closure records (generated view) | keep the CSV writer | OWNER (CLAUDE.md After Work) |
| R9 | Stale REGISTRY.yaml close-time wording (stage it, merge driver, post-merge hooks) | REGISTRY.yaml is already untracked on main, but CLAUDE.md still asks to stage and regenerate it at every close | `git ls-tree origin/main docs/REGISTRY.yaml` empty; 79 REGISTRY tickets | delete the wording; keep on-demand `make docs-registry` | restore the text | OWNER (CLAUDE.md wording) |
| R10 | Five separate hand-close commands (closure record, record_review, done_checker_static, mechanism advisory, docs search) | 5 steps per close, each with its own rules text | CLAUDE.md After Work; 6 HAND-ORCH tickets | one `close_ticket.py` that runs all five and prints one verdict | the five tools stay callable | Mine (tool); OWNER only for the CLAUDE.md text |
| R11 | staging_artifacts -> stored_artifacts move at close | a move step + done-checker check + "written at close" rule; no reader needs the move | CLAUDE.md After Work; 5 STAGING tickets | artifacts stay in one place per ticket | move script stays | OWNER (done-checker = gate) |
| R12 | Search-first HARD rule for known-path lookups | 2 extra calls before any grep, even when the file is already known | brief (3,118 reminders); B3 will measure | keep the rule for investigation of unfamiliar topics; known-path reads exempt | restore the text | OWNER (CLAUDE.md hard rule); evidence from B3 first |
Not retired: #1093 owner log, gate ledger, the no-gaming-gates rule, host serialization (D5), merge authority.

## Test Summary
Each criterion is compared with a record in "Epic Status". The children carry their own tests.

## Files Changed
this ticket and its SEQUENCE.md, moved to done; the children name their own files

## Completion Summary
Planners start and end disposable workers themselves, host jobs go through a queue, and fyi and ack have status lines as another way. Not reached: seats still send fyi and ack messages (AC2). Fewer turns are started by another seat, 75% to 54% for planners, designers and the lead. The after-report credits no saving to a single change.
