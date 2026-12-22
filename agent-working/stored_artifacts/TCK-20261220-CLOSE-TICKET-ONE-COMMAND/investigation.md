---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-CLOSE-TICKET-ONE-COMMAND
artifact_type: investigation
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# Investigation
The five tools a hand close runs, and what their exit codes say:

| Tool | Exit | Note |
|---|---|---|
| `record_hand_orchestrated_closure.py` | 1 on refusal | writes the run, events and working-log rows |
| `record_review.py` | 1 on refusal, including "Review already ok" | needs a recorded hand-close run |
| `done_checker_static.py` | 1 if a condition FAILed | on a ticket under `done/` it runs the finalize part only |
| `mechanism_registry_changed_code_check.py` | 0 always | prints a drift count |
| `docs_search.py` | 0 always | prints `MARKER:{json}`; a failure is the `error` field |

So an orchestrator cannot read report-only results from the exit code; it reads the drift count and the MARKER line.
None of the tools needs to change.
