---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN

## Title
A body born in the world gets its kind's archetype, so that it helps its own

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 4; src 1-50; layers 1

## Request Summary
Found by rpg-designer, checked by rpg-planner on 2026-12-25 in the source (read, not run). A newborn's body is built from its species' `newborn_archetype`, but the archetype's id is not written on it (`_newborn_properties` copies the mother's faction and population keys and the profile ids only). The answer to a reported attack reads `defend_weight` through that id and gives 0 without one. Nothing sets the id later. So every body born in the world never helps its own, its whole life. The same gap makes a grown raider's child a citizen (TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN).

## Scope
1. A newborn carries the id of its species' newborn archetype, the one its body is built from. Not the mother's: hers holds her job (a guard's child is not a guard).
2. The plan lists every runtime reader of the archetype id and what changes for a newborn. Read so far: the newborn role at a birth, the answer to an attack, the quest victim count.
3. No job, gear, role or occupation comes with it (births rulings v2.2 D3 stand).
4. rpg-designer rules before code whether a body at life stage CHILD answers a call for help. Today's town children never do.
5. If the grown raider's child then gets the right role, close the older ticket with this one; its "typed membership" idea stays there otherwise.

## Out of Scope
- The help values per archetype (TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK); this lands before them.
- Parents' care (TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG).

## Acceptance Criteria
- [x] Real kernel, two kinds (a townsperson and a wolf): with answering weights given in the test's own catalog, a born grown body decides as a compiled body of its archetype does; control: the id removed, it does not.
- [x] A newborn's role, occupation, gear, inventory and gold are as before.
- [x] A saved world whose newborns carry no id loads and behaves as before.
- [x] Two generations: a grown raider's child has the raider's role.
- [x] A body at life stage CHILD does not answer a reported attack, every kind; the factor per life stage is data.

## Related Tickets
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
- TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK
- TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG
- TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES

## Related Docs
- docs/mechanics/05_world_evolution.md (births)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN/

## Related Code Areas
- src/entities/archetype_factory.py, src/world/births.py, src/engine/danger_reports.py

## Assumptions / Open Questions
- Scope 4: ruled by rpg-designer: a CHILD does not answer a reported attack, every kind. It covers the report answer only.
- The goblin archer and scout lines can flip from CITIZEN to MONSTER at the grandchild; left to TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN.

## Durable state, lifecycle and clocks
One existing key on the body, written once at birth. No new field.

## Problem
A body born in the world was built from its species' newborn archetype without that archetype's id on it (src/entities/archetype_factory.py:254), and the answer to a reported attack reads its weight through the id (src/engine/danger_reports.py:272). So such a body could never help its own.

## Approach
The newborn's properties take the id of the species' newborn archetype where the other birth facts are written. The report answer multiplies `defend_weight` by a factor per life stage held in the danger settings (child 0, adult 1, elder 1). Left out: the help values per archetype, typed membership, and any job or gear.

## Revert Path
Revert the PR. No saved-state migration: a body without the id behaves as before.

## Implementation Notes
- `_newborn_properties` writes `properties["archetype_id"]`.
- `danger_reports.reported_dangers` multiplies the weight by `life_stage_answer_factor[life_stage]`; the field is new and required in the danger settings record (schema, loader, data file). Chosen there so that no content family or matrix entry is added; the life-stages ticket can add its ages elsewhere without moving it.
- Target order (`reported_ally_attackers`) reads no `defend_weight` and is unchanged.
- Chapter 04 gets one line in its report section, which scored brain PR 2 does not touch.

## Test Summary
Result: passed. Host jobs q682 (881 passed; 5 failures, all the new scenario's own setup) and q685 (the corrected scenario, 7 passed; mypy gate clean). Worlds with births get new digests (the rpg_gate_v2 baseline). No full-world run.

## Files Changed
- src/entities/archetype_factory.py
- src/engine/danger_reports.py
- src/content/danger_settings.py
- src/content/schema.py
- data/content/perception/danger_settings.yaml
- tests/unit/entities/test_newborn_build.py
- tests/unit/engine/test_danger_reports.py
- tests/unit/content/test_danger_settings.py
- tests/mechanic_scenarios/test_a_newborn_answers_for_its_own.py
- docs/mechanics/05_world_evolution.md
- docs/mechanics/04_strategic_cognition.md
- agent-working/tickets/done/TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN.md
- agent-working/tickets/todos/TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN.md
- agent-working/stored_artifacts/TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN/investigation.md
- agent-working/stored_artifacts/TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN/plan.md
- agent-working/stored_artifacts/TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN/test_plan.md

## Completion Summary
A newborn now carries its species' newborn archetype id, and a CHILD gives no answer to a reported attack, by a factor held in data. No live world changes its answers until TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK gives the values.
