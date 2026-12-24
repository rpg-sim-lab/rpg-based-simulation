---
status: historical
layer: strategy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT
phase: done
date: 2026-12-24
tags: []
---

# Test plan

- Scorer: 5, 6, 7, 10 and 11 tiles, with and without a blow, townsperson and guard; lizardfolk toward the town; orc toward goblin at 7 tiles.
- Kernel scenario: 7 and 10 tiles before a blow, the same after one, and a plainly hostile pair at 7 tiles. The two "before" cases fail on the old scorer.
- Hunting: `test_hunting_kill_to_meat.py`, and the wolf-and-person test with a check that terrain takes no health.
- Whole `tests/unit/strategic`, `tests/unit/ai` and `tests/architecture`.
