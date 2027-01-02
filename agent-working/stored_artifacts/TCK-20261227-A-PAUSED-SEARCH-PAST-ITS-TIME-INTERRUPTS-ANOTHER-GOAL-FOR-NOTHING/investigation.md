---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261227-A-PAUSED-SEARCH-PAST-ITS-TIME-INTERRUPTS-ANOTHER-GOAL-FOR-NOTHING
date: 2027-01-02
tags: []
---

# Investigation
Executed: a paused search past `until_tick` bids 30, suspends the running goal, and ends TIME_SPENT at the next pass. `_held_search` does not read the time. Returning no bid is not enough: the record would end SUSPENSION_EXPIRED.

Full record: agent-working/stored_artifacts/TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL/investigation.md
