---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-SLOW-TESTS-THAT-COMPARE-A-SCORE-GRADE-WITH-ITS-PIN-ARE-DELETED
artifact_type: test_plan
date: 2026-12-25
tags: []
---

# Test plan

Written at close (2026-12-25).

- Collect-only count of the corpus file's slow tests before and after.
- `tests/tools`, `tests/unit/tools`, `tests/static`, the audit-mode test and the corpus file without slow tests.
- The slow population tests are not run: nothing in them changes.
