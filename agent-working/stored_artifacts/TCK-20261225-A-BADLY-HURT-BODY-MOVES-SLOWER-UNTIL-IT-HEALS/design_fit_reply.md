---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
artifact_type: design_fit
tags: []
date: 2026-12-25
phase: open
---

# Design-fit reply (architecture-reviewer, mode design-fit, plan version two)

```
DESIGN-FIT TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
Identity: kind = row.id; source = row.measure; held once per kind
Lifecycle: entered and left by settle_body_states at apply, or with_body_states at compile; removed at death; no expiry
Consumers: hunger "weak" unchanged yes; tiredness "weak" unchanged yes (both named in the ticket)
Coupling: none
Accepted coupling: none
Seams: none tied to the first use
Principles: P4, P5, P6, P7 met
Verdict: FIT
Reason: the record, row and five seam signatures name no health or injury case, and a second measure adds a row and a reader without a migration.
```

Added question: can "weak" from hunger be data plus its own start rule, with no change to movement? Yes: one row (`worse_when: above`) and one measure reader that declares `biological` as its input; the validator learns the measure.

Version one was NOT REVIEWABLE (no seam list). After the reply the plan changed one seam: `pace_of(entity)` became `step_cost(entity, tile_cost)`, which names no state either; not re-reviewed.
