---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-CLAUDE-MD-RETIRE-WORDING
artifact_type: plan
date: 2026-12-24
tags: [process-improvement]
---

# Plan

1. Apply patch 1 word for word.
2. Replace `agent-working/staging_artifacts/` by `agent-working/stored_artifacts/` on writer lines only.
3. Docs that repeat the old text: reset map (path, worker row), ticket_reporting, the closure example in the monitoring README.
4. Tests: every test file naming a changed file, plus the paths guard.
