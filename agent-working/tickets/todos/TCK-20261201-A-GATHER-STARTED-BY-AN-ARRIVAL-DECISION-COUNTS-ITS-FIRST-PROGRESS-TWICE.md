---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261201-A-GATHER-STARTED-BY-AN-ARRIVAL-DECISION-COUNTS-ITS-FIRST-PROGRESS-TWICE
phase: open
date: 2026-12-01
tags: []
---

# TCK-20261201-A-GATHER-STARTED-BY-AN-ARRIVAL-DECISION-COUNTS-ITS-FIRST-PROGRESS-TWICE

## Title
A gather started by an arrival decision counts its first progress twice

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-12-01, post-M1, not HARD, on rpg-designer's ruling (drafts/rpg-designer-act-strip-services-rows-ruling.md, 7c86751e).

- EXECUTED by lane A (row B1; refine and apply called directly, not a kernel tick): the decision carries progress_delta 1 and the task, the routing runs the new task in the same refine, so progress went 0 to 2. At most once per gather start.
- The act-proposal strip doesn't cover it: that is scoped to ENTITY_ACT work items, and so is P6.

## Scope
1. A kernel-tick repro on main.
2. Read whether other brain decisions set a task and also carry its effect (checked, not assumed): `eat_at_hunger_corpse`, and action_intent's harvest and craft transfers first.
3. The designer's ruling, then a test and the fix; docs and parity with it.

## Out of Scope
- The act-proposal strip.

## Acceptance Criteria
- The repro is recorded, and if it repeats, one gather start gives one unit of progress.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
- overlap scan: search_docs, graphify and a text search of todos. Nothing open covers it.

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/wear_quest/out_wear_quest_interaction.json (row B1, 66760a9b)

## Related Code Areas
- src/ai/ (arrival decisions), src/engine/pipeline_phases/actions.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
- None new.
