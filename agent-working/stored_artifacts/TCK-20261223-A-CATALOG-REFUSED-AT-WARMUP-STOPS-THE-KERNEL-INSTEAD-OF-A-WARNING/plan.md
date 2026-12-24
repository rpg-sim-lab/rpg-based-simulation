---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING
artifact_type: plan
tags: []
---

# Plan

1. Count the tests that rely on the swallowed error.
2. Warm up strictly, first in `Kernel.__init__`, with no `except`.
3. Raise strict file errors before the cross-checks in `load_all`.
4. Install all consumers from one catalog or none.
5. Rewrite the pins; correct kernel.md, pipeline_contract.md, items_and_inventory.md, 2.287, INFRA-202; add 2.292.

Out: the settings values, an upper bound for the guild utilities, missing optional files.
