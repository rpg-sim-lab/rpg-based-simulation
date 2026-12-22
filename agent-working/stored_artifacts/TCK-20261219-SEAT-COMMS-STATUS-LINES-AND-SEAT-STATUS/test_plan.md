---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS
artifact_type: test_plan
phase: done
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Test plan (tests/tools; no src; scratch state roots under tmp_path; every run through the host queue)
- **status_lines (AC1):** post/read/cursor round trip; `--peek` keeps the cursor; schema errors write nothing; owner_flag only to a lead; question needs requires_action; rotation at 1 MB keeps two generations and a rotated-away cursor returns all; concurrent appends (8 processes x 25 posts, flock) give every line intact and unique ids, no torn JSON; unread count equals unread lines.
- **stop_advisory (AC2):** fires for a long-lived non-lead planner whose last paragraph ends with a question to the user; silent for a lead role, for a statement, for a quoted question inside a code block, for a subagent payload, for a per_ticket role (fixture roster with `lifetime`), and on any error (fail-open: broken payload, missing transcript).
- **seat_hook:** Stop and UserPromptSubmit registration; unread line printed once per change, not twice; errors give no output and exit 0.
- **seat_status (AC3):** the three views from fixtures (instances, a v5-format queue ledger with asked/approved/running/ended rows, status files with an owner_flag first); missing state root prints a clear empty view, exit 0; `--json` shape.
- **compact reconcile (AC4):** a current note gives no /clear line; a stale note (older than the rules page) gives one line naming the flag; other sources unchanged.
Gates before close: touched tests plus every test naming `seat_hook` or `session_start_hook`, `generate_registry.py --check`, ruff clean on new files (docs/guidelines/python_code_standard.md), mypy on the new modules.
