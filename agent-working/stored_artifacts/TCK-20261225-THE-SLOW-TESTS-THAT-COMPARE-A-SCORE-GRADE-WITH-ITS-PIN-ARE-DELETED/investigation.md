---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-SLOW-TESTS-THAT-COMPARE-A-SCORE-GRADE-WITH-ITS-PIN-ARE-DELETED
artifact_type: investigation
date: 2026-12-25
tags: []
---

# Investigation

Written at close (2026-12-25).

- Hits of `grade_stability` outside the corpus file: the known-reds list, its report and module tests, the audit-mode guard, the CI isolation test (a pattern), the resource budget test (a name), two one-off kits with their tests, the held-rows kit (reads its own frozen base), recorded fixtures of old test output (kept), dated docs and parity notes.
- `_anchor`, `_snap_failure` and `_mean_score` in the corpus file are also used by non-slow tests, so they stay.
- No parity ledger entry uses a deleted test as `test_path`.
