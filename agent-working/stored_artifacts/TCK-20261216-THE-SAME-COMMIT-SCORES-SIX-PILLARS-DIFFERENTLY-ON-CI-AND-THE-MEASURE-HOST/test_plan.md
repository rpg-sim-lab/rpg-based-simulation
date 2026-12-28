---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261216-THE-SAME-COMMIT-SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST
date: 2026-12-25
tags: []
---

# Test plan

- Run 1: two keys at main, audit_mode, PYTHONHASHSEED 0 and 1, compared row by row with the nightly artifact.
- Run 2: two keys at `c6952a0ca`, fresh process and one-process sequence, compared with the CI log's engine reports.
- No unit test added: no behaviour changed.
