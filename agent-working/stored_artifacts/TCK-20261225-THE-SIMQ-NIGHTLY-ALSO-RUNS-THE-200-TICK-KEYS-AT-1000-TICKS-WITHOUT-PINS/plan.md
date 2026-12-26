---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS
date: 2026-12-25
tags: [testing]
---

# Plan
1. `long_keys`: each anchored 200-tick key at 1,000 ticks, unless anchored itself. `plan` adds them to the shards and lists them as `unpinned`.
2. `collect` marks their rows and failures. `compare` keeps marked entries out of the previous-night lookup, the failures and so the verdict.
3. `result["long"]` and a short report section: scored keys per pillar at 1,000 and 200 ticks, and the failed runs.
4. Tests with fixture rows; one line in `audit_workflow.md`. One dispatch (needs a push, owner's OK) for the wall time and counts of AC4.
