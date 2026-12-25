---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN
artifact_type: test_plan
date: 2026-12-25
tags: [strategy]
---

# Test plan

One scenario file through the shared runner, default flags: a human town (hall held by the human side).
- idle wolf and idle goblin beside it take neither `guild` nor `town_return`;
- control, same staging: a human still takes the visit and walks to the hall;
- a coin keeper with a nearer hostile hall and a farther serving one heads for the serving one.
Unit rows in one file: TOWN_RETURN per property (coin; settlement home without coin; neither; hostile holder).
`graze_far` known red: switch its assertion back on if it still exists (not found by grep of tests/; checked at code time).
No host job; CI runs them.
