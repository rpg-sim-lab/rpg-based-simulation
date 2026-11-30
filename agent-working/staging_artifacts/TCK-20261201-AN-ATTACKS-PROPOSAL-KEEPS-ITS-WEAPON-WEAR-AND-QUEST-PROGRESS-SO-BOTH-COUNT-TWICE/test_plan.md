---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
artifact_type: test_plan
tags: []
---

# Test plan

Written by rpg-implementer, 2026-12-01; NOTHING RUN for this plan. See plan.md for the test files mapped to the ruling's section 6 and the measure.

## Proof Plan
- level: mechanic scenario through the real tick (Kernel.tick_once), plus a unit test of the boundary allowlist, then the own job (P1-P4, L1) as its own S9.
- proof kind: regression, red first on a scratch copy of main, one mutant (drop the strip).
- oracle source: ch02 section 3 (wear -1.0 per landed swing), the HUNT quest count (one kill, one step), RPG-AUTH-001 (the Trust Boundary preserves only Navigation, Tasks, Interaction), PROG-077, designer 8020e8fb and 300e4b2e.
- expected effect: K -1.0/+1; N -1.0/0; A +1; a ready skill lands once and its second use before cooldown is refused with no cost; a brain decision keeps every field it keeps today.
- selected commands: pytest on the two new files plus the trust-boundary, quest, hunting, combat and architecture directories (marker filter: not slow and not extra_slow); mypy, make code-health, make import-contracts.
