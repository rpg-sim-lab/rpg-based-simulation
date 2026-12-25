---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED
phase: open
date: 2026-12-25
tags: []
---

# Test plan

- Remove the xfail mark; the test passes, and fails without the fix.
- Through the resolver and the apply path: a body loots wood and deposits it in home storage on one tick; totals match; control on two ticks. A kernel run cannot stage it (nothing in the game calls the deposit), so this is the scenario; say so in the PR body.
- Removal larger than bag plus adds; gold unchanged by the new step.
- The existing split-stack suite (its 3000 merged runs) and the goods tests.
- Run: unit resource, engine, observability; architecture.
- A storage that receives and gives one item on one tick (held_after, building stock and home storage all go through `apply_update`).
- PR body: play cannot reach it; Watch line "nothing should change"; no hash or pin moved. It rides as its own commit in the decay-tick PR; if a hash or pin moves it gets its own PR.
