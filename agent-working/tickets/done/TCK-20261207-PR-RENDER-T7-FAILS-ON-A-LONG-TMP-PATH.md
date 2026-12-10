---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261207-PR-RENDER-T7-FAILS-ON-A-LONG-TMP-PATH
phase: done
date: 2026-12-07
tags: [delivery, testing]
---

# TCK-20261207-PR-RENDER-T7-FAILS-ON-A-LONG-TMP-PATH

## Title
pr_render's T7 test fails when pytest's tmp path is long

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Found by the pre-S10 run of the close-check REVERSE branch (agent-working-implementer-u24, 2026-12-07; reviewed by agent-working-planner-u24; lead ruling: file a ticket, with no change in that PR). `tests/tools/test_delivery_pr_render.py::test_t7_verification_has_one_result_one_record_and_gaps_only_when_present` passes or fails depending on the length of pytest's basetemp. The test and its code are the same on main.

Evidence (`/mnt/data2/tmp-u24/close_check_docs/`, script `pr_render_confirm.sh` sha256 32e4e399…, HOST GO, 12:01:49Z-12:02:07Z):
- main 40f51a393 (archive), basetemp `/mnt/data2/tmp-u24/close_check_docs/pre_s10m/pt_test_delivery_pr_render`: `1 failed, 137 passed`, with `AssertionError: assert '… (full text...Test Summary)' == '- Known gap: net untested'`.
- main 40f51a393, basetemp `/mnt/data2/tmp-u24/cc/pm`: `138 passed`.
- The REVERSE branch head 9365a8ad6 behaves the same: it fails under `…/pre_s10/pt_test_delivery_pr_render` and gets 138 passed under `/mnt/data2/tmp-u24/cc/pt`.

## Scope
Make T7's outcome independent of the tmp path length. The likely mechanism, found by inspection and not yet traced by a run, is in `tools/delivery/pr_render.py` on main:
- `_verification_filler` (l.698-705) writes `- Record: <ticket path>, …`, and the ticket path is `posix(Path(ticket["path"]))` (l.599-600). That path is absolute under tmp_path in the test.
- `cap_lines` (l.571-594) costs each line by its wrapped width (`WRAP_WIDTH = 160`, l.526). A long tmp path makes the Record line cost 2, the Verification cap cuts, and the cut adds the `… (full text: …)` pointer where the gap line was expected.

First trace it with one run that prints the rendered Verification lines under both basetemps. Then pick the smaller fix, with its cost stated:
- (a) the test: use a short root, or assert the gap line wherever it sits; or
- (b) the renderer: show the ticket path relative to the repo root when it lies under it. Check first what real PR bodies show today. If real ticket paths are already relative, the bug is test-only and (a) is the fix.

## Out of Scope
- Changing the Verification cap or WRAP_WIDTH.
- Other tests in the file, unless the trace shows the same dependency.

## Acceptance Criteria
1. T7 passes under both a short basetemp and one at least as long as `/mnt/data2/tmp-u24/close_check_docs/pre_s10m/pt_test_delivery_pr_render`. Both runs are recorded.
2. If the fix is (b), a test pins that a ticket under the repo root renders a repo-relative Record path.
3. The other tests in `tests/tools/test_delivery_pr_render.py` still pass (138 today).

## Related Tickets
- TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES: its pre-S10 run found this, and its S10 names it as a known red.
- TCK-20261029-PR-RENDER-KNOWN-GAPS-MISSES-GAPS-STATED-WITHOUT-FAIL, TCK-20261116-PR-RENDER-REVERT-EVIDENCE-READ-AS-KNOWN-GAP: earlier Verification gap-line work.

## Related Docs
- docs/guides/delivery_process.md ("PR Lifecycle")

## Related Stored Artifacts
None.

## Related Code Areas
- tools/delivery/pr_render.py
- tests/tools/test_delivery_pr_render.py

## Assumptions / Open Questions
- GitHub CI uses its own basetemp. Whether CI hits this depends on that path's length; the REVERSE PR's S10 reports what CI shows.
- Needs a host GO for its runs (RPG first).

## Durable state, lifecycle and clocks
N/A: delivery tooling and tests only; no src change.

## Problem
A pr_render test's result depends on how long pytest's tmp path is, so a valid run can go red for reasons that have nothing to do with the change under test.

## Approach
Trace the rendered lines under a short and a long basetemp, then make the smaller fix: the test, or relative Record paths.

## Revert Path
Revert the PR; the test goes back to depending on the path length.

## Implementation Notes
- Docs search at the close head (`docs_search.py --start-sha ce585dda0`, rc 0, `/mnt/data2/tmp-u24/t7_trace/close_1_docs_search.out`): changed files were `CLAUDE.md` (a ride-along commit, not this fix) and `tests/tools/test_delivery_pr_render.py`. It named 2 `required` docs, `docs/engine/contracts/knowledge_gateway_mcp/evidence_identity_kinds.schema.json` and `docs/mechanics/damage_formula_contract.md`, both only because their text mentions `CLAUDE.md`, and many candidates that mention `CLAUDE.md` or `delivery_process.md`. None concerns this test-only change, so no doc was edited. Mechanism advisory: 0 drift findings. done_checker advisory: a bug ticket's Problem wants a `path:line` citation or `N/A: <reason>`; reported, not failed.
- Trace (S9 #1045 7575225818, `/mnt/data2/tmp-u24/t7_trace/t7_trace.py` sha 2b20c374…, rc 0, output `/mnt/data2/tmp-u24/t7_trace/trace.out`): under a 22-character root the Verification lines cost 1 each (Record line 97 wide). Under a 113-character root the Record line is 188 wide and costs 3, and the cap's `… (full text: …)` pointer (184 wide, cost 3) is printed before the Known gap line, so the test's `ver[2]` is the pointer.
- Real bodies: the 20 `- Record:` lines in the last 12 merged PRs (#1077-#1088) are all repo-relative (`agent-working/tickets/done/TCK-….md`); the default tickets root is the relative `agent-working/tickets`. Only the test's absolute `tmp_path / TICKETS` root made the path long, so the bug is test-only and the fix is (a).
- Fix (a): T7 now renders the way production does (cwd is the root, relative tickets root) through one local helper, `_render_from_relative_root`; its assertions are unchanged, including `ver[2] == "- Known gap: net untested"`, so the gap line is still required to be shown. The shared `_render_tickets` helper is untouched. One new test pins that a ticket under a 120-character-deep tmp dir renders `- Record: agent-working/tickets/<id>.md` (no leading `/`, cap cost 1) and shows the gap line (AC2 in spirit; no renderer change, so AC2's relative-path pin is the production behaviour as it already is).
- Left as is: under a long absolute root the pointer line sits before the gap line. That layout is existing renderer behaviour; nothing in production reaches it.

## Test Summary
Result: passed; tests/tools/test_delivery_pr_render.py gives 139 passed under a short and under a 71-character basetemp (138 existing tests plus one new), at 29ed2cb74.
- AC1 (S9 #1045 7575476399, amended 7577378784): short basetemp `/mnt/data2/tmp-u24/t7a` rc 0, "139 passed, 2 warnings in 6.74s" (`/mnt/data2/tmp-u24/t7_trace/ac1_short.out`); long basetemp, 71 characters like the one that failed, rc 0, "139 passed, 2 warnings in 4.92s" (`ac1_long.out`). The first long try errored because the basetemp's parent directory did not exist, with no test run (`ac1_long_try1.out`); the amend added the `mkdir`.
- Trace record: S9 #1045 7575225818, `/mnt/data2/tmp-u24/t7_trace/trace.out` (script sha 2b20c374…).
- AC2: no renderer change was made; the new test pins the repo-relative Record path and its cost of 1 line under a 120-character-deep tmp dir.
- AC3: the other 138 tests pass in both runs.
- mypy_gate rc 0, "0 new errors (baseline holds 1332 entries)". Ruff on the test file: 491 findings against 482 on main, in the annotation and docstring family that tests/tools already carries (ruff is not a gate there, ruling #1045 7521801857).
- Basetemps t7a and t7_longbase removed after the output files existed (S11, log `/mnt/data2/tmp-u24/t7_trace/s11_log.txt`). `t7s` and `t7_trace/long` are left for an owner decision.

## Files Changed
- `tests/tools/test_delivery_pr_render.py`: a local helper `_render_from_relative_root`, T7 renders through it (assertions unchanged), and one new test for the repo-relative Record path.
- This ticket and the monitoring shards.

## Completion Summary
T7 no longer depends on the length of pytest's tmp path. The trace showed the red came from the test's absolute tickets root, which production never uses (the last 12 merged PRs show 20 of 20 repo-relative Record lines), so the fix is test-side: T7 renders from the relative `agent-working/tickets` root as production does, with every assertion unchanged, plus one new test pinning the relative Record path. Under a long absolute root the cap's pointer line still sits before the gap line; that is existing renderer behaviour and is left as is. Nothing in `tools/` changed.
