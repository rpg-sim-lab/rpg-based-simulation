---
status: historical
layer: ai
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN
date: 2026-12-27
---

# Test plan

In `tests/tools/test_session_headless_worker.py` (pack) and `tests/tools/test_session_headless_runs.py` (report, lines), next to the existing tests and with their helpers:

1. Pack of a second run holds the first's evidence, decided, tried and left.
2. Pack after a run without `report.json`: state, commit, changed files, and that there was no report.
3. Pack of a third run: decided and tried of the first, not its evidence.
4. An old `report.json` without the new fields works.
5. At a small cap the ticket, plan and step are whole and "Previous runs" is named as cut.
6. `report` with and without the new arguments.
7. `_describe`: open run without figures; ended run under, at and over the limit.

Run every test file that names a changed module: `git grep -lE "headless_worker|headless_cli|headless_runs" -- 'tests/tools/test_*.py' 'tests/static/test_*.py'`.
