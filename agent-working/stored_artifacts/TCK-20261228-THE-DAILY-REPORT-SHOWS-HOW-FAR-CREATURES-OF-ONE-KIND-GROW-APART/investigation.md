---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART
artifact_type: investigation
date: 2026-12-28
tags: [testing, observability]
---

# Investigation

- The review record holds `kind`, `occupation` and the starting full health of each body once, and `level` and `max_hp` on every change. `Activity` already keeps the last fields of every body ever seen, so both numbers can be made when it is summed.
- Counted by testing-planner (`pairs.py`), pairs of one kind, work and level (2 or more) 10% or more apart: 13 of 165 (8%) in batch 52007441323, 10 of 397 (3%) in batch 52174106328. Humans hold 347 of the 397, because one group of 10 gives 45 pairs. The number moves by several points between days without a cause, so the count of pairs is printed beside the share.
- Same work and same starting health give the same pairs today. The starting health is not used, because birth talent will change it.
- The gap in damage per blow against the same kind of victim is already 10% or more in 60 to 70% of the pairs, because the victims' own gear differs. It would say nothing, so it is left out.
- The posting job imports the report modules with the standard library alone, so the limits travel inside the summary block.
