---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan

Files: `tests/tools/test_ticket_field_values.py`, `test_done_checker_static.py`, `test_route_select_*` (the v1 file `test_delivery_route_select.py`), `test_path_report.py`, `test_delivery_pre_push_advisory.py`, the role-route and role-card tests. Fake runners and temp git repos, as in v1; no network.

## PR A
1. Fields (AC1): `## Route` accepts R0-R3 and rejects `R4`, `r1`, empty; `## Estimate` accepts `files 3; src 1-150; layers 1` and rejects a missing key or an unknown band; `## Escape Of` accepts `none` and `TCK-… / #1088` and rejects free text; a ticket dated before the cut-off with none of them passes; the same ticket dated after fails; the tier-derived mismatch is reported.
2. route_consistent (AC2): declared R2 vs computed R1 passes, equal passes, declared R1 vs computed R2 fails; no field on an old ticket is NA; a computed-route failure (router raises) is `unknown`, never a pass.
3. Staging by route (AC4): R1 requires none (passes with no staging dir), R2 requires plan.md and test_plan.md and fails without them, R3 requires all three; a ticket without the field uses its tier (hotfix none, standard three); the frontmatter and tags checks follow.
4. Trigger set: the shipped levels are `parity_symbol_pair r3`, `mechanisms r2`, `test_weakening r2`; each level (`r3`, `r2`, `info`) gives its route for a fixture diff; a missing key raises `ValueError` naming it; a `::` pair changes the route to R3 and still names the symbol.
5. Replay re-pin: the fixture with the three flags gives the new shares within ±1 (R0 16.5, R1 47.7, R2 15.6, R3 20.3); the docstring lists the from-to.

## PR B
6. Re-route signal (AC3): a fixture diff over 2x the estimate's src lines or files prints the re-route line; at exactly 2x it does not; heavier-than-declared prints it; the pre-push check fires on the same diff and is silent without a `## Route`.
7. path_report (AC5): per-route rows and an escape count per route from fixture runs and tickets; old runs count under `(no route)`.
8. Roster (AC6): `tools.sessions.route` names agent-working for each of the six paths; the generated role cards equal a fresh generation; the existing route tests pass.
9. Selector call (AC7): a fake selector emits `# step 0`, `# route r2; <rule>`, `test a.py [T]`, `test tests/mechanic_scenarios [K]`, `cmd …`, `gap …`, `changed …`, `note …` and an unseen set letter `Z`: tests and cmds are parsed, the unseen letter is kept, unknown prefixes are ignored; `cmd` lines print unfilled; a missing selector, a non-zero exit and an empty output each give `scope: unknown (<reason>)` and no exception; `--value-change` is passed for a data/ path and for a changed src constant only when the route is R3, and a changed constant on a non-R3 route is an info reason.
10. Constant detector: a changed module-level and a class-level literal is found; a changed non-literal, a dunder and a new name are not.
11. AC8 is a process check: the workflow edit text goes to the lead before any `.claude/workflows` change (recorded in the ticket).

## Mutants (killed only if the failing set grows over M0)
A: route_consistent comparison reversed; staging by route reads tier again; mechanisms level r3; weakening level r3; `::` pair level info; Tier-derived check dropped; cut-off ignored. B: re-route at 2x uses `>=`; selector prefix parsed by position; unknown letter dropped; `--value-change` always on; value-change on a non-R3 constant; `(no route)` rows dropped.

## Run list before each S10 (planner decides the run slots)
The touched test files, every `git grep -l` hit for the changed modules in tests/, the role/route tests (B), ruff counts against the tests/tools baseline, mypy_gate with `--summary-out`, `generate_registry.py --check` after the last commit, and, for A, the fixture replay.
