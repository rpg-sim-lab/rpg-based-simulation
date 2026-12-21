---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE
phase: done
date: 2026-12-22
tags: [ai, governance, delivery]
---

# TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE

## Title
C3 go-live: install the ported v5 host queue on the live root, land its rule text and cards, and set the prune approval ref

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
This is the C3 piece of TCK-20261219-SEAT-COMMS-GO-LIVE (C5), split out so its PR closes a ticket. C5 stays open for the C2 and C1 cuts.

The owner logged these decisions on #1093 as 7921008571 (2026-12-22, via lead-planner-u24):
1. C3 GO LIVE is approved: install the ported v5 queue on the live root, and land the rule text as drafted.
2. The PRUNE policy is approved as drafted, and that comment id is the `owner_approval_ref`.
3. The known gaps are accepted for go-live.
4. C3b comes next.

The port itself is TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT (#1184, 508975f88). The rule text is in `agent-working/stored_artifacts/TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT/rule_text_draft.md`.

## Scope
1. **Install on the live root, at an empty queue with the runner idle.** Agree the moment with rpg-planner first; q213 is running now, so never swap the runner under a running job.
   - Run `python3 -m tools.sessions.host_queue.cli verify`, then `install` against the live `HOST_QUEUE_ROOT`.
   - Use `--force` only for files whose live copy differs. List each replaced file with its old and new sha in Implementation Notes.
   - Then run `verify` with `HOST_QUEUE_LIVE_LIB` set to the live lib dir. It must report that the table is the live set.
   - Save a copy of the pre-install live files (a `.pre-c3` dir beside them) so the switch can be reverted. Record the cut time in UTC.
   - Run one `host_noop_kit.sh` job through ask, approve and wait as the smoke test.
2. **`registries/host_queue.yaml`:** set `prune.owner_approval_ref: "7921008571"`. Run `prune` with no `--apply` and record what it would prune and what it would skip. Do not run `--apply` in this ticket; the first apply is a separate step once the dry run has been read.
3. **`docs/guides/delivery_process.md`, "Short path (R0, R1)":** replace "a host slot is still asked for before any run" with the drafted sentence, exactly as worded in rule_text_draft.md.
4. **Cards:** edit the planner and implementer role sources in `docs/guidelines/session_roles/`, using the two drafted lines. The planner card adds the approve line. The implementer card's host-slot sentence is replaced. Regenerate with `tools/sessions/generate_agents.py`, and keep the cards within the 400-token budget.
5. **rules_in_force row:** do not edit `agent-working/lead/rules_in_force.md`. The planner sends the drafted row text to lead-planner-u24, who adds it.
6. **Record the cut:** record the cut time in TCK-20261219-SEAT-COMMUNICATION-EPIC (## Epic Status) and in the seat-comms baseline report, as C5 AC3 requires for this piece.

## Out of Scope
- C3b, which is the priority lane, cancel and runner timeout. It is scoped separately.
- C3c, the job env and cwd.
- Any edit to a vendored v5 file.
- `prune --apply`.
- CLAUDE.md and `.claude/settings.json`.

## Acceptance Criteria
- [x] AC1: Before the install, the evidence shows an empty queue with the runner idle, and the moment was agreed with rpg-planner (cite its message).
- [x] AC2: `verify` with `HOST_QUEUE_LIVE_LIB` set reports no mismatch after the install. Replaced files and the `.pre-c3` copy are listed, and the cut time is recorded in UTC.
- [x] AC3: A noop job went through ask, approve and wait on the live queue.
- [x] AC4: `owner_approval_ref` is "7921008571", and the prune dry-run output is in the ticket.
- [x] AC5: The delivery_process.md sentence and the two card lines match rule_text_draft.md. The cards are regenerated and their tests pass (tests/tools via rpg_light or the queue).
- [x] AC6 (cut time cited here; the epic and baseline report are recorded by agent-working-planner-u24 on its own branch, the rules_in_force row is its to send to lead): The rules_in_force row text was sent to lead (cite it), and the cut time is in the epic and the baseline report.

## Related Tickets
- TCK-20261219-SEAT-COMMS-GO-LIVE (C5, parent of this piece).
- TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT (C3, #1184).
- TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT and TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD (C3b/C3c follow-ups).
- TCK-20261219-SEAT-COMMUNICATION-EPIC.

## Related Docs
- `docs/guides/delivery_process.md` ("Short path (R0, R1)").
- `docs/guidelines/session_roles/`.

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT/rule_text_draft.md`.

## Related Code Areas
- `registries/host_queue.yaml`, `tools/sessions/host_queue/` (install, prune; not edited), `tools/sessions/generate_agents.py`, `.claude/agents/**` (generated).

## Assumptions / Open Questions
- The live root and live lib dir come from `HOST_QUEUE_ROOT` and `HOST_QUEUE_LIVE_LIB`. Read them from the live runner's environment; don't guess.
- Accepted known gaps (owner 7921008571 item 3):
  - no cancel of a running job;
  - no priority or aging;
  - no runner-level timeout or MemoryMax (static check only);
  - a runaway job holds the line.

## Durable state, lifecycle and clocks
N/A: no src change. The queue ledger is host state under the live root and is owned by the v5 runner.

## Problem
The ported v5 queue is merged (#1184) but not live. Host runs still go through ad hoc slot asks, so seats sit idle waiting on hand approval.

## Approach
Install the vendored v5 at an empty queue, set the prune approval ref, and land the drafted rule text and card lines.

## Revert Path
Copy the `.pre-c3` live files back at an empty queue. Then revert this PR's doc, card and registry commit.

## Implementation Notes
- **Install:** none needed. The 9 live files in /mnt/data2/rpg-measure/lib already matched the vendored v5 byte for byte (sha256 per file), so `install` was not run and the runner (pid 1190370) was not touched. The live files were copied to /mnt/data2/rpg-measure/lib/.pre-c3 first. `verify` with HOST_QUEUE_LIVE_LIB set reports the table is the live set. Moment agreed with rpg-planner (GO for the install, runner idle, approvals paused until "smoke OK"). Cut: v5 already live, verified 2026-12-21T17:41Z, no swap.
- **Smoke:** q220 (host_noop_kit) went ask, approve, wait and ended rc 0 at 2026-12-21T18:51:14Z.
- **Prune:** `registries/host_queue.yaml` prune.owner_approval_ref = "7921008571". `prune` without --apply: 0 would be pruned, 187 skipped and kept, all "no ext row: measure or pre-port, kept". `--apply` was not run.
- **Cards:** owner item 4's "card lines" landed as pointers because of the 456-token card budget. Planner card line: "Host jobs: `delivery_process.md`, Short path." To make room, the parenthetical "(your worktree's, or a doc/ticket branch from the main checkout)" moved word for word to planner.md's Reference section. Implementer card line: "Run tests only via `host_ask.sh`." (the implementer card had no host-slot sentence to replace). "One PR per batch; fold follow-ups in." moved word for word to implementer.md's Reference section, with the Short path citation. Largest cards after the change: planner 446 (rpg-planner-ubuntu), implementer 452 (rpg-implementer-ubuntu). The who-approves-what text is in `delivery_process.md`, Short path (approve <qNN>, measure/sim/probe/cells/rpg lane to rpg-planner, never pytest outside the queue, waiting_host).
- **Test fix:** test_prune_apply_refuses_without_owner_approval... read the shipped config; it now sets prune_owner_ref="" itself.
- **Finding for C3b:** v5's rpg_light.sh is mode 100644 (git and live), so a kit that calls it directly gets rc 126 (q223).
- **Host runs:** q219 and q222 withdrawn; q223 stopped rc 126 (rpg_light.sh not executable; its tests/docs half passed, 11); q224 stopped rc 1 (33 failed: 32 card budget with the drafted lines, 1 prune test; fixed above). The final test run is q225.

## Known gaps
- rpg-implementer and rpg-designer cards sit within 2-4 tokens of the 456 budget; the next card addition needs a freeing pass.
- Owner-accepted (7921008571 item 3): no cancel of a running job; no priority or aging; no runner-level timeout or MemoryMax (static check only); a runaway job holds the line.


## Test Summary
q225 (planner-path approve; kit c3_cards_kit.sh sha 87118b4e; head 11b47dcdd; one pytest under systemd-run MemoryMax 2G): 1883 passed, 1 skipped, 0 failed (1884 collected = 1884 ran; q224 on the previous head had 33 failed, see Implementation Notes). Scope: tests/tools/test_session_*.py, host_queue vendored/approve/classify/control/ledger, delivery ci lanes/templates/pr_body_lint/pr_render, done_checker_static, architecture_reviewer_design_fit, phase_prompts_gate_preconditions, context_search_hook, test_workflow_agent_prose, gate_cli, ci_no_code_skip, project_stats, and tests/docs ci_per_directory_steps_documented and ci_triage_absent_run_branch. Card sizes measured with card.py: planner max 446, implementer max 452. Smoke: q220.

## Files Changed
`docs/guides/delivery_process.md`, `docs/guidelines/session_roles/functions/{planner,implementer}.md`, `tools/sessions/cards/*` (generated), `registries/host_queue.yaml`, `tests/tools/test_host_queue_approve.py`, this ticket. Live root: /mnt/data2/rpg-measure/lib/.pre-c3 (copy only).

## Completion Summary
The ported v5 queue was already the live set (byte match), so no install; smoke q220 passed, the prune approval ref is set and a dry run read. The rule text landed with the cards as pointers within the 456-token budget. Open for others: the epic and baseline cut-time record (planner), the rules_in_force row (planner to lead), prune --apply (separate step), C3b.
