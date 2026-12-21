---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE
phase: open
date: 2026-12-22
tags: [ai, governance, delivery]
---

# TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE

## Title
C3 go-live: install the ported v5 host queue on the live root, land its rule text and cards, and set the prune approval ref

## Status
INPROGRESS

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
- [ ] AC1: Before the install, the evidence shows an empty queue with the runner idle, and the moment was agreed with rpg-planner (cite its message).
- [ ] AC2: `verify` with `HOST_QUEUE_LIVE_LIB` set reports no mismatch after the install. Replaced files and the `.pre-c3` copy are listed, and the cut time is recorded in UTC.
- [ ] AC3: A noop job went through ask, approve and wait on the live queue.
- [ ] AC4: `owner_approval_ref` is "7921008571", and the prune dry-run output is in the ticket.
- [ ] AC5: The delivery_process.md sentence and the two card lines match rule_text_draft.md. The cards are regenerated and their tests pass (tests/tools via rpg_light or the queue).
- [ ] AC6: The rules_in_force row text was sent to lead (cite it), and the cut time is in the epic and the baseline report.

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

## Test Summary

## Files Changed

## Completion Summary
