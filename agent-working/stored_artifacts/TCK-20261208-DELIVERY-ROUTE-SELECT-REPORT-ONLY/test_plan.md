---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan

## New: tests/tools/test_delivery_route_select.py (temporary git repos; no src import)
- AC1: each trigger alone (data/config/content; state.py; migration; fixtures/baselines; src 401 / 151 / 150 lines; 6 and 5 src files; two layers; two domains; api; workflows; new public def vs new private def; mechanisms path; removed assert, removed test, added skip/xfail, edited assert not a hit); max-wins; docs only = R0; docs/parity_ledger|mechanics|engine alone = R0; excluded monitoring paths ignored; file-only citation = no trigger; hunk inside vs outside a cited symbol; deleted cited function; multi-path evidence gives each path only its own symbol.
- AC1 real-shape control: one evidence string copied from the real ledger for the parser.
- AC2: fixture shares pinned ±1 point; row count pinned.
- AC3: a test file that only says `legality` as a word is not a hit; dotted, from-import (single and parenthesised) and path forms are.
- AC4: each of (a)(b)(c) met / not met / not applicable on fixture diffs; parametrize with 1 vs 2 cases; two calls with equal vs different literals.
- CLI: `--json` shape; `--expect` exit 3 only when heavier; unreadable diff -> unknown, exit 0.
- AC5: pr_render body has the Route line for ticket and ticketless renders; a raising runner gives `Route: unknown`; post_close_check has the route line in state info, and `main` returns 0 with an R3 diff and with a router that raises.
Fixture inputs differ in kind, per the §3 rule this ticket adds.

## Mutants (against the M0 baseline; killed only if the failing set grows)
Drop each trigger in turn; flip max to min; count file-only citations; bare-stem pattern; route line as a flag state.

## Existing files to run (every `git grep -l` hit in tests/ at a1b596a52)
- pr_render: test_delivery_pr_render.py, test_delivery_templates.py, test_lifecycle_section.py, test_pr_body_lint.py, test_test_scope_coverage_static.py
- post_close_check: test_post_close_check.py
- Also: test_agent_working_paths_guard.py (tests/tools changes), test_generate_registry.py (no drift).
changed_files.py and mechanism_registry/registry.py are imported, not changed. The grep is repeated at the implemented head.
Known red: test_delivery_pr_render T7 fails with a long basetemp (ticketed); run with a short one.

## Checks
ruff and mypy (`--explicit-package-bases`) on the changed files, compared with the base. Each pytest teed to a .out under /mnt/data2/tmp-u24/, rc 0 and a summary line required.

## Proof Plan
The fixture share test plus the per-trigger tests show the router computes variant B; the real PR body and close-check line on this PR show the wiring.
