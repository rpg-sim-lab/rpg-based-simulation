---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261103-A-CREATURE-WITH-BOTH-NEEDS-PRESSING-NEITHER-SLEEPS-NOR-FEEDS-ENOUGH
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
- level: unit rows, three scenes, a count in three worlds before and after
- proof kind: a collapse holds to hunger 95, a chosen sleep to 57
- oracle source: rpg-designer 2027-01-02, rule 5
- expected effect: no row of collapses; starved within a day after a collapse does not rise
- selected commands: `pytest tests/mechanic_scenarios/test_a_hungry_sleeper_gets_up_to_eat.py tests/unit/engine -k "interrupt or sleep"`
