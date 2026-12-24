---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS
artifact_type: investigation
tags: [testing]
---

# Investigation — TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS

Written at close (2026-12-24) from the ticket and the job outputs; the plan itself went to testing-planner by message.

- data/runs: the pre-#1227 test fails on exactly the foreign folder (`{'run_of_another_worker'} == set()`); the current test passes.
- V5: kernel mode NORMAL all 30 ticks, ledger live. The 6 forced bodies are in entity_updates on only some ticks (main 11 to 16 of 30 each; fe6ed0b79 only body 4). Never red in any order or seed tried. Cause not found.
- No P0 found: the acting events are identical across seeds.
