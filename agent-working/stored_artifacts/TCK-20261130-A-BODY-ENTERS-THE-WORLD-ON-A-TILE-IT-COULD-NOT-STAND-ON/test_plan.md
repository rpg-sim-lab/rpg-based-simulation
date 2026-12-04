---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON
artifact_type: test_plan
tags: []
---

# Test plan

Written at close (2026-11-30, rpg-implementer-3); the expectations were in the test file docstring before the first run.

tests/unit/world/test_a_body_enters_the_world_on_a_standable_tile.py (16 tests, green; 13 of 14 red on main at the first run): the edge-row repro (69.0, 10.0, not (69, 8)); the interior control (68, 58); building, blocked and WALL twins; the no-tile raise; the births-path edge birth and its mutant; a real Kernel tick_once edge-row birth with no living body outside the world, and its mutant; regional boss, lair occupant, calamity boss and territory mob with every tile blocked, and the retries; the identity of the core function and legality's two names; spawn_monster still raising.
S10 on the final head: see the ticket's Test Summary. Not run: a gate world.
