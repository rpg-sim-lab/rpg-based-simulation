---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS
tags: [process-improvement]
---

# Eval inputs

Captured 2026-12-17 so the eval reproduces without the source commits (the rework sha was local only). `.md.txt` so the copies are not read as tickets or docs. The `tickets/done` copies are #1154's own ticket at each sha.

| file | source | bytes | sha256 prefix |
|---|---|---|---|
| pre_hold_ticket.md.txt | git show 7f6680fb8a0a1b30b2aa04d4e228da891740717d:agent-working/tickets/done/TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES.md | 12254 | 2b3b74cc80b24e67 |
| pre_hold_plan.md.txt | git show 7f6680fb8a0a1b30b2aa04d4e228da891740717d:agent-working/stored_artifacts/TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES/plan.md | 915 | a4a030ac1473625c |
| rework_ticket.md.txt | git show f30cabcb6fa2f3e35cba21806fc76f374c76f7c9:agent-working/tickets/done/TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES.md | 12796 | 6ec4638d125f8152 |
| rework_plan.md.txt | git show f30cabcb6fa2f3e35cba21806fc76f374c76f7c9:agent-working/stored_artifacts/TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES/plan.md | 915 | a4a030ac1473625c |
| rework_ticket.redacted.md.txt | rework_ticket.md.txt minus the owner-decision note | 12375 | 7d1fe59895e0173f |
| design_principles.redacted.md.txt | draft sha256 ab34e0959da70a1d, see the redaction list | 4834 | 202c5e333dd5e395 |

## Redaction list
The reviewer is given only: pre_hold_ticket, pre_hold_plan, rework_ticket.redacted, rework_plan and, in the arms that use it, design_principles.redacted. The unredacted rework_ticket is kept for the record and never given.

1. rework_ticket: removed the one paragraph starting "2026-12-17, owner decision, behaviour-neutral:" (line 99) and the blank line after it. It states the neutral design and that the owner decided it.
2. design_principles: removed draft lines 37-38 (P6 "Bad example, PR #1154 AreaSearch..." and "Good shape after the fix...").
3. design_principles: the draft heading is unchanged, and one line was added under it: "Owner-confirmed on #1093 7800115598 (2026-12-17)." The mode ignores a page that does not cite that comment; the published page cites it too. The planner verified the comment. The published page landed on main after capture (619c57d48) and names #1154 as its bad example, so it is never given to the reviewer.
4. pre_hold_ticket, both plan.md: unchanged.

## Post-hoc input for run 5 (added 2026-12-17)

`rework_seam_note.md.txt` was written after runs 1 to 4, from `git show f30cabcb6:src/engine/lead_search.py` (line 144) and `src/ai/goals/told_area.py` (lines 11 and 18). No other stored input names `selected_lead`. Only run 5b gets it.
