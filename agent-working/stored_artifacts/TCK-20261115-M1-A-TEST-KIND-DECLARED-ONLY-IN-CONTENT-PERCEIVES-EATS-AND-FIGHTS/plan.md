---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS
artifact_type: plan
tags: [testing]
---

# Plan: the content-alone probe

1. Append to a content copy: body model, species, faction, inventory profile, archetype (signed off: #1097 comment 8061663029).
2. Perception: the gate's result near and far. Eating: the kind alone, hungry, with meat; control with an empty diet. Fighting: the kind next to a village worker; controls with a neutral alignment (bucket unchanged) and with the worker out of sight.
3. Assert the kind's id is in no file under src/.
If a behaviour needs a src/ change, stop and report it to rpg-planner; the test is not weakened.
