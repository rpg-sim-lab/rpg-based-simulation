---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE
artifact_type: test_plan
phase: done
date: 2026-12-20
tags: [testing]
---

# test_plan for TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE

## Proof Plan

- Level: unit tests on GitHub CI (no `src` import, no host slot, no local pytest); one host run for AC4 through the queue.
- Proof kind: positive and negative cases per rule on synthetic changed-path sets and on fixtures cut from real q94 section-3 outputs; the stage end to end with a fake process, like the static stage's tests.
- Oracle source: q94's section 3 (r2_kit_v1.sh and its out_v5 pytest outputs, measurement disk) for the completeness and red parsers and the selection rules; the owner rule #1093 7709730784 for the @slow rule; the ticket's AC list.
- Expected effect: a changed path in a mapped package selects its test dirs with @slow included; every `src/` package is mapped or reasoned; a pytest output with fewer outcomes than selected, no summary or INTERNALERROR is a STOP; a head red also red on base is "pre-existing", head red only is a FINDING.
- Selected commands: `gh workflow run test.yml --ref testing-behaviour-kit-tests-stage` (Tools a-e and f-z run tests/tools).

## Cases
- Selector: one case per top-level `src/` package (parametrized from the real tree), a package with no dir reported, a changed test file selected, `always` present, named-module grep (dotted path and file stem; a stem inside a longer word is not a match), @slow dir included (marker is `not extra_slow`), config validation errors (unknown key, missing package, missing dir).
- Completeness: fixtures from q94 outputs (xdist "N workers [K items]" form and the plain "collected N items / M deselected / K selected" form); equal, short, no summary, INTERNALERROR.
- Reds: `FAILED`/`ERROR` lines in both plain and `[gwN]` forms; a status word in a test name or message is not a red; unique and sorted; cap handling.
- Comparison: head-only red, both red, no file at base.
- Stage: fake process end to end (clean, a regression, pre-existing, shortfall STOP, busy host rc 9 between commands); basetemp removed after the `.out`.
- Report: the slow block and the Helper shas heading wording.
