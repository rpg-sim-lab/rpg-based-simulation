---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK
artifact_type: investigation
tags: []
---

# Investigation: a kill lost when the victim also acts

*Written at close (hand-orchestrated, owner-directed, #715 7254824036 option A1): reconstructs what was done, not a pre-implementation plan.*

- Executed on main 8bf2d56e6 (lane A, probe_c.py): goblin 1 lethal-hits orc 2, the orc also has an ATTACK queued; the orc ends alive at hp 1.0 with FAILURE/TARGET_INVALID.
- Inspected: the loop sorts actors by id; the merged defender update is written to `refined_entity_updates[2]`; the orc's turn then fails legality on its dead working body and `:260` rebuilds from the ORIGINAL update, discarding the merge. `:287` and `:383` have the same shape.
- Reach (executed): a lethal hit can reach only the legality branch (a dead body fails legality first); the readiness branch loses a non-lethal hit; `:383` was not reached by a real action (inspected: none found) so it is tested with a stubbed `execute_action`.
- Through the kernel an unready actor is filtered before the phase, so the readiness test drives the phase directly.
