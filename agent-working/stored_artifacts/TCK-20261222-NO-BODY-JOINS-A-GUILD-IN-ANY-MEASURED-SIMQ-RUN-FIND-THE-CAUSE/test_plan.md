---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE
artifact_type: test_plan
tags: []
---

# Test plan

`tests/mechanic_scenarios/test_guild_join_through_kernel.py` (@slow, real kernel):
- flag OFF: the hero holds a join project and gets a membership record;
- flag ON (kernel default): strict xfail citing the ticket;
- control, no hall: no join project and no record.

Each join case also asserts the flag value the kernel ran with.
