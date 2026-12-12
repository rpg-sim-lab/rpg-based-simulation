---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT
artifact_type: test_plan
phase: open
date: 2026-12-12
tags: [testing, regression]
---

# test_plan for TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT

- AC1: one block per new unowned id, none for owned or listed ids; fences; last green known and unknown; closed tracker; chunking (`tests/unit/tools/test_slow_regression_report.py`).
- AC2: the draft passes `validate_frontmatter`, `ticket_field_values`, the lifecycle and PR-field checks; names the owner (`test_slow_red_ticket_draft.py`).
- AC3: the entry lints, expires in exactly 14 days, matches its id and no sibling; a matched id is refused.
- Golden fixture regenerated on purpose: the added comments, the state block's sha and one log message.
- AC4 is after merge; AC5 is the PR's quoted doc text.
