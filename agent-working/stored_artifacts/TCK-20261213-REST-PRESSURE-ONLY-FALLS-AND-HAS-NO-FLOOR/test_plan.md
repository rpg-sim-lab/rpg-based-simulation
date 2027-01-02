---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
- level: unit rows, an old checkpoint, a run with equal behaviour
- proof kind: nothing reads or writes the field, and an old save still loads
- oracle source: rpg-designer 2027-01-02, rule 6
- expected effect: same trace, other hash
- selected commands: `pytest tests/unit/core tests/unit/observability tests/integration -k "checkpoint or vitals"`
