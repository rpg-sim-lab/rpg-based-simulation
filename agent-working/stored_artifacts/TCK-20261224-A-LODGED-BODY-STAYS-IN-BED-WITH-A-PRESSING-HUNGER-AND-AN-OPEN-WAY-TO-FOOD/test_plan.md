---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD
artifact_type: test_plan
tags: []
---

# Test plan (written at close)

## Proof Plan
- Level: unit (tactical decision) and integration (real kernel).
- Proof kind: behaviour rows, controlled scenarios, one mutant.
- Oracle source: Mechanics Bible chapter 04 (standing needs, SURV-07) and rpg-planner's rulings.
- Expected effect: a woken lodger or sleeper leaves to eat; no walk under a held sleep; no charge while a body stays in bed.
- Selected commands: the host kit's pytest over the scenario, walk-step, finished-objective, blow-wakes, rest-in-place and building-arrival test files, `-m "not extra_slow"`.
- Unit rows: walk ends a held sleep after a wake; wake tick, own tile, search and awake body keep their behaviour; a lodger keeps the rest it holds, with and without gold.
- Real-kernel scenarios, default flags, with a no-food control: lodger at inn and home (human, goblin), rough sleeper, collapsed sleeper, a woken lodger that picks rest again and is not charged twice.
- Probes: goblin with no known food over 1,000 ticks (collapses, moves while asleep); writer trace of the second charge on main and head.
