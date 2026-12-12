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

## Proof Plan

Written at close (2026-12-12) from the tests that ran; the plan above is the one written before implementation.

| criterion | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | unit | example tests on fixture junit and known-reds files | ticket AC1 | one block per new unowned id, none for owned or listed ids | `pytest tests/unit/tools/test_slow_regression_report.py` |
| 2 | unit | draft output checked by the real ticket validators | ticket AC2, the ticket format rules | the draft passes and names the owner from the table | `pytest tests/unit/tools/test_slow_red_ticket_draft.py` |
| 3 | unit | entry loaded and linted | ticket AC3, the known-reds lint | expires 14 days out, matches its own id only | `pytest tests/unit/tools/test_slow_red_ticket_draft.py tests/unit/tools/test_known_reds.py` |
| 4 | none before merge | closed on fixture evidence | ticket AC4 | first new unowned red after merge is triaged | none |
| 5 | review | doc text quoted in the PR | ticket AC5 | the owner's merge approves it | none |
