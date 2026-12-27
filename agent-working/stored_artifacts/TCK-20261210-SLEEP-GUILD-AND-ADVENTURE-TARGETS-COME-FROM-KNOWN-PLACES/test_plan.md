---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
artifact_type: test_plan
tags: []
date: 2026-12-26
phase: open
---

# Test plan: PR A (beds and gone places)

Written at close (2026-12-26), from the tests committed with the change. Not run yet: results are TBD(q754).

- Real kernel: `tests/mechanic_scenarios/test_a_tired_body_walks_only_to_a_bed_it_knows_of.py` (knows an inn: walks; does not: does not walk).
- Selection: `tests/unit/engine/test_a_bed_is_chosen_from_known_places.py`.
- Record and old saves: `tests/unit/engine/test_known_place_refusals.py`.
- Allow-list: `tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py` (6 S2B_II rows).
- Changed expectations (approved by rpg-planner): the other test files listed in the ticket.
- Also before readiness: hunger rows, gate-world digest moves, `tests/architecture`, mypy, the code-health gate, slow tests in touched domains.
