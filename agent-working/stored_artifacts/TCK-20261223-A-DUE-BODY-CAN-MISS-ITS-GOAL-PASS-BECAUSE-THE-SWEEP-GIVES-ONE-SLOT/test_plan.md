---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT
phase: inprogress
date: 2026-12-23
tags: [strategy]
---

# Test plan (every run through the host queue)

1. Unit, new cases in `tests/unit/domains/optimization/test_strategic_work_queue.py`: urgent bodies above the budget, several due bodies, sizes of the due set that share a factor with cadence 10 and 20;
   each due body served within N - s + 1 passes, for s = 1 and s > 1. With urgency flipping between passes, and N = 1. Stun on alternate passes; a death in the due class; interval 5 at cadence 1 (40 calm bodies, 8 queued). With sweep interval 3 and cadence 20. Red on main.
2. Unit: urgent tiers and queue length unchanged against main on the same state.
3. The red case `test_an_escalated_need_is_never_refused_for_capacity_through_the_real_kernel.py::test_a_hungry_entity_past_the_onset_at_a_full_cap_gets_a_hunger_project_and_eats`,
   unedited, this change merged onto step A head c0ae1285a. Red: stop and tell rpg-planner. Whether it turns green is not predicted.
4. Existing importers of `work_queue`, `tests/mechanic_scenarios`, mypy, health, parity gate.
5. Probe, base against head, same worlds and seeds: per tick the goal passes and concern passes run; the `cadence` argument the pass receives; due bodies not in the queue (misses) over due bodies; longest run of misses per body; not-due bodies per tick that lose a slot they had on base. Equal hash for the head under
   `PYTHONHASHSEED` 0 and 1.
6. Risk list: the 7,200-tick run and a landing window.
