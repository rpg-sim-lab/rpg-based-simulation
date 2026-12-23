---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
artifact_type: test_plan
tags: [process-improvement]
---

# Test Plan (stage B)

- Normal: each generator on the real registry writes its view with every mechanism id (verification, registry, HTML), every system name (rollup) or at least one mechanism (priority).
- Failure: an unparseable registry exits non-zero and writes nothing, for all 5.
- Regression: tests/unit/tools, tests/docs, tests/static, tests/architecture, and the tools and visual_assets tests that name a changed file, on the queue, with the local view copies absent.
