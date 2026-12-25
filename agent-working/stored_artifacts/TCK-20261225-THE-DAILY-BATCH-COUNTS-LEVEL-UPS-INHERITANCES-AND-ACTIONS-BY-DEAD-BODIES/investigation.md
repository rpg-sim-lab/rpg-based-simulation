---
status: historical
layer: testing
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES
phase: done
date: 2026-12-25
tags: [testing]
---

# Investigation: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES

Read from the code, then checked with one probe (host job q529); the figures are in the ticket's Implementation Notes.

- Level-ups: the recorder counts an event type before it can drop it, so the cell's count is complete.
- Inheritances: the run ledger's transfer tally, key `group|INHERIT|result`, on the heir; a body absent before or after the tick is skipped.
- Acts after death: an attack row keeps only the last attacker, so blows come from the replay's `fight_blows`; moves only exist in the replay.
- No record holds the order inside a tick.
