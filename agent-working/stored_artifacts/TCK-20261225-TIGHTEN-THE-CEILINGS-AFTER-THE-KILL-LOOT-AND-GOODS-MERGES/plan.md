---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-CEILINGS-AFTER-THE-KILL-LOOT-AND-GOODS-MERGES
artifact_type: plan
phase: done
date: 2026-12-25
tags: []
---

# Plan — TCK-20261225-TIGHTEN-THE-CEILINGS-AFTER-THE-KILL-LOOT-AND-GOODS-MERGES

Route R3 asks for this file. Written at close, from the run as it was made.

1. Scratch venv at the uv.lock tool versions; `codebase.health scan`, then `tighten`, under a 3G cap on CPUs 0-3.
2. Put main's line back for every row in a file of the ticket's Scope 2.
3. `check`; then merge each open src/ PR with the head in a scratch tree and run `check` there.

Revert: one commit, `codebase/baselines/code_health_exceptions.jsonl` only.
