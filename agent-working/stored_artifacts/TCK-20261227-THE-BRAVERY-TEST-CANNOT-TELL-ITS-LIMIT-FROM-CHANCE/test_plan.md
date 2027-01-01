---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE
artifact_type: test_plan
date: 2027-01-01
tags: [testing]
---

# Test plan

| criterion | shown by |
|---|---|
| the scene passes for three kinds with every row | the four rows, one test id per kind |
| both controls | equal bravery; the two data weights at 0 |
| a retune does not break the scene | the in-between gap is found from the game's own comparison |
| the scene can fail | control 2 is the in-between row with the effect removed, so that row would be red without bravery |
| the world-wide test | unchanged in this step; the owner decides |

Run: the new file, `tests/static`, mypy on the new file, through the host queue.
