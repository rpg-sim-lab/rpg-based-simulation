---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED
phase: done
artifact_type: test_plan
date: 2026-12-22
tags: []
---

# TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED — test plan

- U-01: hostile SHOPKEEPER is not a candidate.
- U-02: SHOPKEEPER candidate has cost_gold 0 and no poor penalty (replaces test_role_1_magic_number_disclosure).
- R3-09: non-HERO quest benefit equals the route's expected benefit.
- R3-14: HERO quest project score unchanged by role (rewrite test_role_biasing).
- R3-15: two HERO parents give the same genetics as two CITIZEN parents with the same seed.
- Dead rows: existing tests of the touched modules; drop the tests of deleted code.
- Scoped unit dirs: domains, world, progression, strategic, core, engine, content_semantics; then tests/architecture. One pytest at a time, after checking a free place.
