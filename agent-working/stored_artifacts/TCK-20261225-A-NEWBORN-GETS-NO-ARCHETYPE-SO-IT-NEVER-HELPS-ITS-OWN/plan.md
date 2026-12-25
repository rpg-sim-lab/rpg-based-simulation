---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN
artifact_type: plan
tags: []
date: 2026-12-25
phase: open
---

# Plan: a newborn carries its species' newborn archetype id

One small PR from `da8b18ed7`. No line shared with scored brain PR 2. Readers and limits: `investigation.md`.

1. `archetype_factory._newborn_properties`: write `archetype_id` = the contract's id (the species' newborn archetype, not the mother's).
2. `danger_reports._defend_weight`: a body at life stage CHILD weighs 0. ELDER and ADULT as declared. **WAITING on rpg-designer** (the rule is one line; dropped if children answer).
3. `tests/unit/entities/test_newborn_build.py` asserts the id is absent today; it now asserts the species' id. This changes a test expectation: your OK needed.
4. `docs/mechanics/05_world_evolution.md`, births: one line that the newborn carries the id. The child rule gets a line in the reported-attack section of chapter 04.

No job, gear, role or occupation is added. No data value changes.

**Acceptance criterion 1 cannot pass as written** (no newborn archetype has an answering weight). Proposal: the real-kernel scenario gives the two newborn archetypes an answering weight in the test's own catalog, and proves the born grown body decides as a compiled body of the same archetype does. Alternative: wait for TCK-20261222 and land after it.

**New generation effect:** the goblin archer and scout lines can flip from CITIZEN to MONSTER at the grandchild. Proposal: state it in the ticket and leave it to the older ticket's "typed membership" idea; or rpg-designer rules now.

## Deviations
- Step 2: the child rule is not a life-stage branch in code. A factor per life stage in the danger settings data (child 0, adult 1, elder 1) multiplies `defend_weight` (planner and rpg-designer ruling).
- Step 4: the chapter 04 line is not written, because scored brain PR 2 changes that file.
