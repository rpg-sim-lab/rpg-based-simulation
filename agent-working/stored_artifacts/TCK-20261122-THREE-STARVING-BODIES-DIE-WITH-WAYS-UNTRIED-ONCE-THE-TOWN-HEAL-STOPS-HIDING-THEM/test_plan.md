---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM
artifact_type: test_plan
tags: []
---

# Test plan (written at close, 2026-11-30)

No code changed, so no new test. The existing lint tests/unit/tools/test_known_reds.py reads the real known file and asserts that no entry's owner ticket is in done/; it must pass with the three entries removed and this ticket closed (to run when the host slot allows). The gate itself is the check: a returning V3 row reads UNOWNED.
