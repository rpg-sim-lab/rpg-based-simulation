---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT
artifact_type: test_plan
tags: [process-improvement]
---

# Test plan

Written at close.

- AC1: a child pytest run of a src-free test file leaves no `src` module in sys.modules.
- AC2: a child process computes the canonical state the old way and another the new way (conftest first, then src); the digests are equal.
- AC3: one dirty and one restored test per fixture (item, resource, registries item, catalog); the mocked-rng fixture is covered by the existing kernel tests in the full run.
- AC4: base and head kit over tests/unit, tests/integration, tests/architecture; compare failing ids.
