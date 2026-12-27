---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
date: 2026-12-25
tags: []
---

# Design-fit review (rerun on the revised plan)

```
DESIGN-FIT TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
Identity: task action REST_AWAKE; no new stored field
Lifecycle: created on arrival or own tile; ends on recover's end lines, a walking step, a lost bed or a new goal's task; cleared in the action phase
Consumers: adventure recovery route unchanged yes (act), no (end rule keyed to recover); no second one found
Coupling: none in the act or bed seams; recovery_* functions are recover's own policy
Accepted coupling: none
Seams: none tied in shared seams
Principles: P1, P2, P5, P6, P7 met
Verdict: FIT
Reason: The act and its bed properties are named neutrally, and the start and end lines sit in recover's policy and data.
```

Conditions on this reading (not a change of verdict):
- `recovered_rest_ends` must act only when the current project is recover, and leave any other holder's act alone.
- The winner floor 20 should be read from where it is already defined, not copied (P7).
