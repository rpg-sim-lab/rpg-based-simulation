---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-ARTIFACTS-ONE-LOCATION
artifact_type: plan
tags: [process-improvement, agent-monitoring]
---

# Plan

1. `tools/agent_working_paths.py`: `ticket_artifacts_dir()`: the staging folder while it exists, else the stored folder.
2. Use it in the four done checker checks and the plan gate. `check_migration_complete` already passes a ticket whose
   artifacts were written straight into the stored folder, so it is unchanged.
3. `.claude/agents/done-checker.md` and `docs/guides/delivery_process.md`: name both folders.
4. A reopened ticket (closed on the merge base) must change one required stored file.
5. Writers (cards, workflows, `CLAUDE.md`) unchanged until the owner approves the wording.

Rollback: move an open ticket's folder back to `staging_artifacts/` and revert.
