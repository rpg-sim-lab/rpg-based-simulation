---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-CLAUDE-MD-RETIRE-WORDING
artifact_type: test_plan
date: 2026-12-24
tags: [process-improvement]
---

# Test plan

No behaviour under `src/`. Run every test file that names `settings.json`, CLAUDE.md or a changed card, prompt or doc, plus `test_agent_working_paths_guard.py`: `tests/tools` through `rpg_light.sh`, the rest through the host queue. No new test: the edits are wording, one `ask` rule and one hook pattern, both the owner's patch.
