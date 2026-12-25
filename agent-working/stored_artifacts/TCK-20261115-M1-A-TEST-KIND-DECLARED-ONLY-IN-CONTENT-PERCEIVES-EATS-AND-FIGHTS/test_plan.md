---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS
artifact_type: test_plan
tags: [testing]
---

# Test Plan: the content-alone probe

Command: `pytest -q -p no:cacheprovider --basetemp <dir on /data> tests/integration/content/test_a_kind_declared_only_in_content_perceives_eats_and_fights.py`.
The same file runs again on the milestone 1 record commit (AC1). The run waits for rpg-planner-ubuntu's word on the host window.
