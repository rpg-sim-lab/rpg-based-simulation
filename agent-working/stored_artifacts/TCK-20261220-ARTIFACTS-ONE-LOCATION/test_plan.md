---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-ARTIFACTS-ONE-LOCATION
artifact_type: test_plan
tags: [process-improvement, agent-monitoring]
---

# Test plan

`tests/tools/test_ticket_artifacts_location.py`, each planted defect in both folders: missing file, blank file, invalid
frontmatter, no artifacts, split folders, docs coverage, plan gate, no-move close, the old staging-then-move close, reopened with old or changed files, and the three readers.

Light run: `rpg_light.sh` on the `tests/tools` files naming the changed files. Tests outside `tests/tools` run in CI.
