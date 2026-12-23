---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-CLOSE-TICKET-ONE-COMMAND
artifact_type: test_plan
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# Test plan
`tests/tools/test_close_ticket.py`: all steps pass (exit 0); done-checker FAIL (exit 1); report-only findings (WARN, exit 0); a tool that crashes, times out or prints no result (FAIL, exit 1); already-recorded ticket (recorder not run); no run and no recorder arguments (FAIL); review ref handed to `record_review.py`; the five called scripts accept the flags used.

## Proof Plan
- level: unit, with a fake subprocess runner
- proof kind: regression tests
- oracle source: the exit codes and output lines of the five tools as read in investigation.md
- expected effect: one command, one verdict; non-zero only for a blocking failure or a crash
- selected commands: `rpg_light.sh <tree> -q tests/tools/test_close_ticket.py`
