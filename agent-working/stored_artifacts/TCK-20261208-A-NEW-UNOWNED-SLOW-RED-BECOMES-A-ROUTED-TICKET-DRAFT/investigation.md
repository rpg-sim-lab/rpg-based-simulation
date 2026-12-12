---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT
artifact_type: investigation
phase: open
date: 2026-12-12
tags: [testing, regression]
---

# investigation for TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT

## Findings (source read)
- `slow_regression_report.py` posts `NEW:`/`FIXED:` comments and keeps `failing` and `first_seen` in a JSON state block. It keeps no sha and no failure message.
- A skipped scheduled run (`slow_regression_gate.py`) leaves the issue untouched, so the state block reflects only runs that reported.
- `ci_junit_summary.parse_testcase_records` already gives each failure's message with the full assertion block.
- `core_rpg_report`'s import prefixes cover five gameplay domains only, so "an RPG test" cannot mean "has a gameplay import": the table places tools, perf, codebase and API paths first, then any `src` import.
- `known_reds.lint_known_reds` rejected every `[` in `match`, which `glob.escape` writes.
