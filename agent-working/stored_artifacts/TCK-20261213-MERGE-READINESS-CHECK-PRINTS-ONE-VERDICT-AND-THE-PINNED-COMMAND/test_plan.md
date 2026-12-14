---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan

All tests use fake gh/git runners, in the pattern of tests/tools/test_delivery_pr_status.py `FakeRunner`. The own-diff hash also gets one scratch-repo test, because it depends on real git pathspec behaviour.

## Proof Plan

| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | unit | fake runner | plan steps 1-10 | each failing check alone gives NOT READY and names itself; all passing gives READY and the command holds the full 40-hex head; a short sha or a mismatched ls-remote fails head; PENDING, FAILING and UNKNOWN each fail ci; ahead/behind and owner-text never change the verdict; no `gh pr merge` call is ever made (FakeRunner.calls) | pytest tests/tools/test_delivery_merge_ready.py |
| 1 | unit | scratch git repo | hand-made branches | own-diff hash: unchanged when only docs/REGISTRY.yaml or a shard changes, or after a merge of main; changed when an own file changes | pytest tests/tools/test_delivery_merge_ready.py |
| 2 | executed | real run | gh on #1118 (merged) | prints every line and NOT READY on pr; the output is pasted in the ticket | python3 tools/delivery/merge_ready.py --pr 1118 |
| 3 | unit | existing tests | tests/tools/test_delivery_*.py | no regression | the run list below |

## Run list
`tests/tools/test_delivery_merge_ready.py`, `tests/tools/test_delivery_pr_status.py`, `tests/tools/test_delivery_verify_record.py`, every other `tests/tools/test_delivery_*.py`, plus any test that `git grep` finds naming `pr_body_lint` or `classify`; ruff on the new files; mypy_gate; `generate_registry.py --check`. Needs an rpg-planner host slot, asked through the lead.
