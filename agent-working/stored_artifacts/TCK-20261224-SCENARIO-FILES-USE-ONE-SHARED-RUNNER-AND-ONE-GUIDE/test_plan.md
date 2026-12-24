---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE
date: 2026-12-24
tags: [testing]
---

# Test plan

## Proof Plan

- Level: unit tests of the runner and the check, one real-kernel worked example.
- Proof kind: each new refusal fires on one planted case and stays quiet on its control.
- Oracle source: the ticket's acceptance criteria and the nine rules in investigation.md.
- Expected effect: same final hash under a faked slow clock; a rule off in the control only and back on afterwards; a failed setup check stops before
  the first tick; a new self-built file fails; the example eats with food and does not without it.
- Selected commands: in CI, `pytest tests/unit/tools/test_scenario_staging.py tests/mechanic_scenarios tests/tools/test_mechanic_scenarios_use_the_shared_runner.py tests/unit/resource/test_inheritance_moves_goods_once.py`.
