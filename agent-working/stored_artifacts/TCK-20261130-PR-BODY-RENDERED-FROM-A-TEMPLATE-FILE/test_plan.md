---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE
artifact_type: test_plan
tags: [delivery, ai]
---

# Test plan

These tests run offline, using tmp_path fixtures. The tests in `tests/tools/test_delivery_pr_render.py` that already pass on main must keep passing, except where they assert What landed or Why: update those to the new layout and name each one in the Test Summary.

Command: `/mnt/data/Working/rpg-based-simulation/.venv/bin/python -m pytest tests/tools/test_delivery_pr_render.py tests/tools/test_delivery_templates.py tests/tools/test_pr_body_lint.py tests/tools/test_lifecycle_section.py tests/tools/test_ticket_field_values.py tests/tools/test_done_checker_static.py -q`. It runs only after rpg-planner gives a host slot.

| # | Test | AC |
|---|---|---|
| T1 | Template parsing: order, caps and optional sections are read from the file. An unknown filler, a missing `## Review notes`, a missing `Closes:` and a non-positive cap each raise `TemplateError`. | AC1, AC2 |
| T2 | Reordering two sections in a temporary template reorders the body. Changing Problem's cap from 4 to 2 changes the output. Neither needs a code change. | AC1 |
| T3 | The body has no What landed or Why. A ticket missing Problem, Approach and Revert Path renders `(none recorded)` for each. | AC3 |
| T4 | Caps: a 10-line Problem renders 4 lines plus the `… (full text: <path> ## Problem)` pointer. A 300-character line counts as 2 lines. Text within the cap is not cut and has no pointer. | AC4 |
| T5 | A fenced code block in Approach renders as `(code: see the diff)`. Change contains no file list. | AC5 |
| T6 | Fallbacks: with no Problem, an investigation `## Root Cause Analysis` (stored or staging) gives its text. With neither, the result is `(none recorded)`. Change ends with one `Leaves out:` line built from Out of Scope. | AC6 |
| T7 | Verification shows one `Result:` line (the `Result:` line is preferred over the first line) and one `Record:` line that includes a named `.out` path. Gaps are listed only when present. A gap line already shown is not repeated. The revert-evidence skip still applies. | AC7 |
| T8 | A PR with several tickets: one `**<id>**:` block per ticket in each ticket-sourced section, with the cap applied to each block. | AC3, AC4 |
| T9 | `--check`: a body rendered from the template compares equal. An old-layout body reports differences and exits 0. | AC8 |
| T10 | Lint: the lifecycle line passes in Behaviour change, and also in Verification during the cut-over. A missing line is advisory and exits 0. With the template file absent, the fallback heading is used. A workflow test pins the sparse-checkout list, which has both paths. | AC9 |
| T11 | `check_pr_fields` gives NA for a grandfathered ticket and for an epic. A bug with no `path:line` gives FAIL, a bug with `N/A: reason` gives PASS, and a feature with text gives PASS. The done_checker adapter maps the result to OK/WARN/NA and never fails. | AC10 |
| T12 | `.github/pull_request_template.md`'s H2 list equals the template's non-optional H2 list, in the same order. `test_lifecycle_section.py` reads the template. | AC11 |
| T13 | On the #1027 fixture (a copy of `agent-working/tickets/done/TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN.md` with Problem, Approach and Revert Path added), every ticket-sourced section is within its cap, Problem names `movement.py`, and no paragraph repeats. | AC12 |

Additions from the designer's review (amendments B-D):
- **T6b:** a `### Root cause` under `## Findings` stops at the next `###` or `##`. The text after that heading is not included.
- **T9b:** a body that contains `## Governing paths touched` compares equal under `--check`. A live body that is missing it, when the diff touches a governing path, reports a difference.
- **T14:** a ticketless render (`--theme` plus `--why`) has the template's headings, and has no What landed, no Why and no "Changed files" list. Behaviour change carries the lifecycle line with `N/A: no ticket on this branch`, and pr_body_lint passes it.

- **T15** (amendment E): the date in CLAUDE.md's "required from <date>" sentence equals `ticket_field_values.PR_FIELDS_REQUIRED_FROM`. This mirrors the existing pin between `pr_body_lint.LIFECYCLE_REQUIRED_FROM` and the lifecycle constant.

This ticket is dated 2026-11-30, so `check_pr_fields` returns NA for it (grandfathered). The dogfood render in plan §7.6 still exercises the three fields.

**Revert evidence** (designer amendment A). Never use `git stash`, because the stash stack is shared, and never `git checkout <rev> --`. Write main's renderer into a scratch directory:

```
git show origin/main:tools/delivery/pr_render.py > <scratch>/pr_render.py
```

Then run T1-T8, T13 and T14 against that copy, for example by putting `<scratch>` first on the import path in a one-off conftest or with an env switch. All of them must fail. Record the result in the Test Summary as one `Revert evidence: <method>, <N> of <M> FAIL` line.
