---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS
artifact_type: plan
tags: [simulation-quality]
---

# Plan (written at close)

1. Read how the grade test treats a known annotation.
2. Date each failing anchor from git history and compare offset 0 at its measuring tree with the anchor.
3. Read the CI push job logs since that tree, pair by pair, and the slow job junit.
4. Group the 143 rows by first red commit, then recommend per group. No anchor or test change.
