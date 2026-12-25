---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING
artifact_type: test_plan
phase: done
date: 2026-12-24
tags: []
---

# Test plan

- `tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`: real kernel, default flags, shared runner. A guard strikes a wolf for a neighbour, for a merchant, and for one of its own from a faction at peace with wolves; a wolf strikes a person for a packmate. The control is a fed attacker that bites nobody.
- Same file, one report staged: no strike when the report names nobody, when a guard at peace with wolves sees a wolf hurt by a spider, and when the victim is of another wild kind.
- Same file: a guard that cannot win never strikes; a hunted body that cannot win acts the same with and without the reason; an orc is struck as before.
- `tests/unit/engine/test_side_defence.py`: whom a body stands up for, who counts as an attacker, permission without a target, no permission without a report or out of sight.
- `tests/unit/engine/test_danger_reports.py`: the kept report, with two kinds of holder and two kinds of attacker; the full list about one attacker; the stable order.
- The existing danger, town defence, permission and appraisal tests run unchanged.
