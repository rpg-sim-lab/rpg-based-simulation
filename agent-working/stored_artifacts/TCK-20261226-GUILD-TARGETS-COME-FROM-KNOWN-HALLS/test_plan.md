---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS
artifact_type: test_plan
tags: []
date: 2026-12-26
phase: open
---

# Test plan

Real kernel, default flags, shared scenario runner (`tests/helpers/scenario.py`), each with a control that differs in one thing, two kinds that keep coin:
- Knows the hall: walks there and joins. Knows none: no guild_join project, although a hall stands.
- The remembered hall is held by a hostile faction: no walk.
- Taken over unseen: walks there once, does not join, the refusal is stored on the tick the project ends, no second walk inside the recheck window.

Unit rows:
- The same seeded sign read by a human and a wolf: yes and no.
- A changed holder is stored at the next sight.
- An older save loads with no holder; the canonical form of a sign without a holder is unchanged.
- `sign_serves` for holder unknown, friendly, hostile.
- A served arrival clears a membership refusal; a bed or trade refusal of the same place is kept.
