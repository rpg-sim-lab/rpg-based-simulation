---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-CLOSE-TICKET-ONE-COMMAND
artifact_type: plan
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# Plan
1. `tools/gate_checks/close_ticket.py`: run each of the five tools as a subprocess, print its output under a header, then one line per step and one verdict.
2. Record step: if a hand-close run exists for the ticket, say so and write nothing; else pass every argument this tool does not own to the recorder.
3. Exit 1 when the record, review or done-checker step fails, or when any tool crashes, times out or prints no result. Report-only findings are WARN and exit 0.
4. Tests with a fake runner; one test that the five scripts exist at the called paths and accept the flags used.
5. One paragraph in `docs/agent-monitoring/README.md`. CLAUDE.md wording stays with TCK-20261220-CLAUDE-MD-RETIRE-WORDING.
