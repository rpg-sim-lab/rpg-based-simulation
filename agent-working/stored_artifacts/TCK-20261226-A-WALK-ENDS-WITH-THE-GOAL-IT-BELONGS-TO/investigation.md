---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO
date: 2026-12-26
tags: [cognition]
---

# investigation: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO

Read, not run, unless it says probe. Paths under `src/`.

**Seen (probe on the goblin rows head):** a goblin reaches a rounds point, its goal ends as arrived, and the point stays set as its target with no goal until the next goal.

**Ends that leave the target:** strategic completions (`systems/strategic_systems/intelligence.py`: hunger, fatigue, career change, own land), blockers and material, detour, harvest, rejection limit, blocker timeout, shop gone, engage and report ends; outside the pass: `engine/building_arrival.py`, seek-work arrival in `engine/tactical_objective.py`, guild visit and join, paid information. It is overwritten only when a new goal writes a tile target.

**Clears that exist:** unenterable target and way-round arrival (`engine/movement.py`), suppressed destination and rest-here (strategic pass). None clears a target because the body stands on it.

**Readers with no goal:** movement walks an idle body to the target and back to it (`engine/candidate_selector.py`); the interaction phase starts looting or channelling what lies at it (`engine/pipeline_phases/interactions.py`); a group takes a leader's tile as its shared target (`systems/world_systems/groups.py`). Nothing refuses to start because a target is set.

**A second defect, not fixed here:** a project end clears `current_project_id`, so the work queue's transition tier does not fire (`systems/strategic_systems/work_queue.py` 112-115); the body waits for the cadence before it decides again. Asked whether that is meant.
