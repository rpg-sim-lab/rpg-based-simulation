---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS
artifact_type: plan
tags: [observability, testing]
---

# plan: TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS

1. `corpus.py`: drop the kernel fixture path and its regeneration; clear the rollback-flag variables in the scenario subprocess.
2. Characterization test module: module-scoped two-run fixture per world, three property tests, hand-built `body_died` and `combat_damage` tests; docstring states the loss.
3. Delete the fixture. No src change.
