---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS
artifact_type: report
phase: done
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Rule text draft (NOT applied): cross_session_messages.md and the escalation table

Wording source only. Owner #1093 7880739749 adopted the H4 table, so C2 writes it into docs/guides/cross_session_messages.md (Revision 2). The `--runs` mention in the stalled row is conditional on C1.

## cross_session_messages.md, replacement for the first Classes row and the Envelope
- Messages are only for blocking questions, findings and authority decisions. `fyi` and `ack` become status lines (`python3 tools/sessions/status_lines.py post ...`); a seat reads its own with `status_lines.py read`.
- `needs_user: yes|no` in the envelope is replaced by a status line of kind `owner_flag`, sent to the lead seat only; the lead alone turns it into an owner ask. A long-lived seat that is not the lead never asks the owner directly (a Stop-time advisory flags it).

## Escalation table (roles review H4): who handles each state
| State a phase or seat ends in | Handled by | Within | Next step |
|---|---|---|---|
| question (for planner) | the named planner | its next stop | answers in the next phase prompt |
| question (for designer) | the planner forwards it, or the designer answers in plan.md or its rulings file | planner's next stop | planner resumes the implementer |
| blocked (a denied call, a missing allow) | the planner | next stop | planner fixes the allow request, or asks the lead; never worked around |
| stalled or died (silent run, dead process) | the planner via reconcile | next planner SessionStart or `--runs` | resume, restart fresh from files, or split the phase |
| waiting_host | the runner; the planner only on `waiting_host` past the max wait | queue order | planner resumes with the console path when the job ends |
| owner_flag | the lead | its next stop | the lead turns it into an owner ask on the approvals log, or answers from existing rules |
