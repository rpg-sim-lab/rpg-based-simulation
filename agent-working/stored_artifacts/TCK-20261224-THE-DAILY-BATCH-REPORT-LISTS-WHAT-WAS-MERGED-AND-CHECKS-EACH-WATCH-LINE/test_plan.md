---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-THE-DAILY-BATCH-REPORT-LISTS-WHAT-WAS-MERGED-AND-CHECKS-EACH-WATCH-LINE
phase: open
date: 2026-12-24
tags: [testing]
---

# Test plan

`tests/unit/tools/test_nightly_batch_watch.py`: which lines count, parsing and malformed lines, the six results, a cell with no data, the carry
over (seen, dropped after 7, old summary), a failed body read, a failed section, the workflow permission. AC1 from git on the real range. AC6 from
one real cell on the host.
