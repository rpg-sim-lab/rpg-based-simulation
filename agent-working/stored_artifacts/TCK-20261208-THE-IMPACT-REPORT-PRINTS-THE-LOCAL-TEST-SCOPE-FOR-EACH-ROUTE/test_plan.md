---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE
artifact_type: test_plan
tags: [testing, delivery]
---

# Test plan

New `tests/unit/tools/test_route_scope.py`, on a small fixture repo under `tmp_path`:
- determinism: two runs byte-identical; sorted; more than 60 selected files all printed (AC1)
- one positive and one negative per class: SCAN, GOLD_NAME, REPO, GOLD_TXT, each AST rule, R name rule, I (AC2)
- fully-slow file dropped; r0 prints only checks and validators; r3 prints `full-path`
- each r0 `--check` script exists and declares `--check`
- T commands equal `test.yml`'s run lines with the two CI reporting flags removed (AC3)
- docstring sentence and gap lines present (AC4); v0 output unchanged (existing impact-report tests)
- AC5: inspected on the S2a file list; recorded in the ticket
Run: under the owner's hand route scope after merging main, `-n 1`, on a host GO with an S9.
