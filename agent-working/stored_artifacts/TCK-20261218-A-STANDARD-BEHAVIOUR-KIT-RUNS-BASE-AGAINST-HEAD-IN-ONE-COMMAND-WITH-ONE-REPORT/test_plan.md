---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT
artifact_type: test_plan
phase: done
date: 2026-12-18
tags: [testing]
---

# test_plan for TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT

Written at close.

| AC | tests |
|---|---|
| AC1 | tests/tools/test_behaviour_kit_parts.py (config, flags, versions, host gate, pass rule, exit codes, report schema, rerun) and test_behaviour_kit_run.py (stage order, stops, exit 9, dirty checkout) |
| AC2 | parser tests on tests/tools/fixtures/behaviour_kit/q94_section1 |
| AC3 | `test_only_the_runs_own_ids_are_removed_and_the_removed_list_is_in_the_report`, `test_the_worktrees_and_the_mypy_caches_are_gone_afterwards` |
| AC4 | host run, pending HOST GO |
| AC5 | mypy and code health on the package, pending HOST GO |

## Proof Plan

- Level: unit on GitHub CI (no `src` import, no host slot); one host run for AC4.
- Proof kind: positive and negative cases per rule; parsers on a real-shaped fixture; end to end on a real temporary git repo with a fake process.
- Oracle source: q94 section 1 real output (food-taboos-r2 out_v1 and out_v5) for the parsers and summaries; the exit-code table in the ticket for the codes; the q113 report for the real run.
- Expected effect: a head with new findings exits 1, a clean head 0, a STOP 2, a busy host 9; an empty or summary-less `.out` is never a pass.
- Selected commands: `gh workflow run test.yml --ref testing-behaviour-kit-runner` (Tools a-e and f-z jobs run tests/tools).
