---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
phase: open
artifact_type: test_plan
date: 2026-12-25
tags: []
---

# Test plan

Real kernel, default flags, at least two kinds, each with a control. Scoped runs only, one pytest at a time.

## Partner
- No partner for 500 ticks: no partner blocker stored, no walk to the town centre. Control: a blocker with a place is still walked to.
- Own offer open, or just expired: nothing recorded as "no partner".
- Asked person within a day: not asked again; a newcomer is; the same person after the data-file day is.
- A helper accepted and finished the task: not asked again before the day is over; another helper can be asked.
- Scorer (second commit): first blocker without a place, second with one: the second is chosen. None with a place: 0.
- Full bag, no blocker walk, and the body still goes to town by TOWN_RETURN (a kind that uses the town). Service refusal: no walk back to the refusing place.
- Two contracts whose tasks differ only in a non-key field count as the same task (once such a field exists). No task: no offer.
- `task` None: canonical state unchanged. Drop count resets between runs.
- Several willing neighbours, one live agreement for a task: one helper. Control: the agreement ends, the next is asked. A second, different task may ask.
- Update: test_cooperation_intent_bridge.py, test_social_cooperation_scenarios.py:102-103, decision-service tests on DEFER.
- Six bodies in range, five asked: the sixth is asked.
- The ask memory: written with the offer in one update; readers ignore past ticks; pruned at the next write; over the cap a drop is counted; canonical state unchanged while empty; checkpoint round trip and an old checkpoint filled with {}.
- Askers: one animal beside one person.

## Material
- Failed harvest (its own step): no material blocker. Missing recipe item: one blocker naming the item. Out of stock: errand to that shop fails, no item blocker.
- Blacksmith: a blocker staged earlier in the same tick survives the crafting blockers.

## Rows added after the count (2026-12-25)
- Scenario: a body with a material blocker still gets its item or meal by another goal (TOWN_RETURN: full bag, sells or eats), with a control. If TOWN_RETURN does not carry it, stop and tell rpg-planner-ubuntu before the PR.
- Congestion blocker ends after a free step. Control: the body is still blocked, or stepped back onto its last tile: it stays. Red before the change.
- Congestion blocker ends when the body has no walk target, and is not filed again from a stale count.
- No errand while it stands. Control: a blocker that names a place still gives one.
- A live resolve_blocker project names the congestion blocker and the body makes a free step: blocker removed and project ended in one update; no project is left naming a gone blocker.
- A congestion blocker with no last-seen tick: stamped, no crash, removed only by a later step.
- One free step, blocked again on the next tick: a new blocker may be filed; it wins no choice and starts no errand.
- The removal event of a free step carries its own reason, not QUIET_SPELL.
