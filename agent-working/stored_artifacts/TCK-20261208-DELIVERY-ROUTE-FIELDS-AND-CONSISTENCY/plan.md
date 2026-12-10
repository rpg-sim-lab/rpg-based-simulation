---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: delivery routes v2

Ticket Scope 1-9 in order. Line counts are hand-written lines, estimates from the files' current shape; tests are counted apart. Total about 520 code and 600 test lines, so two PRs.

| PR | Scope items | Code | Tests |
|---|---|---|---|
| A | 1 fields, 2 route_consistent, 4 staging by route, 9 trigger-set data change | about 230 | about 300 |
| B | 3 re-route signal, 5 path_report, 6 roster, 7 selector call, 8 workflow (plan only) | about 290 | about 300 |

PR B follows PR A: it reads the `## Route` and `## Estimate` fields and the new trigger levels.

## Items, files and cost
1. **Fields** (A). `tools/ticket_field_values.py`: `## Route` enum R0-R3 through `check_body_field_enum`; `## Estimate` one line `files <n>; src <band>; layers <n>` (bands `0`, `1-150`, `151-400`, `400+`, the router's caps) validated by a regex; `## Escape Of` optional, `TCK-… / #<PR>` or `none`. All three required only from `ROUTE_FIELDS_REQUIRED_FROM` (Q1); earlier tickets are not asked. `## Tier` stays and is checked as derived (R0/R1 → hotfix, R2/R3 → standard) as a reported mismatch (Q6). About 60 code, 80 test lines (`tests/tools/test_ticket_field_values.py`).
2. **route_consistent** (A). `done_checker_static.py`: new `check_route_consistent(ticket_path, base_ref)` calls `route_select.compute(...)` on the ticket's commits (merge base with origin/main to HEAD) and compares with the declared `## Route` by rank: declared ≥ computed passes, lighter fails; no field on an older ticket is `NA`. Registered in `run_static_precheck` as an advisory line (Q2). About 50 code, 80 test lines (`tests/tools/test_done_checker_static.py`).
3. **Re-route signal** (B). `route_select.py`: `--estimate "files N; src BAND; layers N"` and a `reroute_reasons` using the data file's `reroute_factor` (2): the diff exceeds 2x the estimate's src lines or files, or the computed route is heavier than declared. It prints as an info line and keeps `--expect`. `pre_push_advisory_hook.py`: one advisory check (I) that reads the branch's open ticket's `## Route` and `## Estimate` and prints the same line. About 70 code, 80 test lines.
4. **Staging by route** (A). `check_staging_artifacts_complete` and the two other `tier == "hotfix"` branches (frontmatter at l.474, tags at l.1075) read the declared route when the ticket has one, else fall back to tier. R0 and R1: none required; R2: `plan.md` and `test_plan.md` (the investigation folded into the plan); R3: all three. About 40 code, 80 test lines.
5. **path_report** (B). The closure record (`record_hand_orchestrated_closure.py`) and the run record gain a `route` key read from the ticket's `## Route`; `path_report.py` groups by route beside tier (rows `(no route)` for old runs) and counts `## Escape Of` per route from the done tickets. About 60 code, 60 test lines. Q4.
6. **Roster** (B). `registries/session_roles.yaml`: six owns globs on the agent-working domain (`tools/ticket_field_values.py`, `tools/validate_frontmatter.py`, `tools/tag_registry.py`, `tools/layer_registry.py`, `tools/working_log_writer.py`, `tools/generate_registry.py`); regenerate role cards with `tools/sessions/generate_agents.py`; test: `python -m tools.sessions.route` names agent-working for each of the six. About 12 hand lines plus the regenerated cards, 20 test lines.
7. **Selector call** (B). `route_select.py`: `scope_lines(result, changed, value_change, run_command)` runs `python -m tools.test_architecture.impact_report --route r<n> --format paths --paths <changed...> [--value-change]` through the injected runner; parses by line prefix (`# step 0`, `# route` first token after it, `test <path> [sets]`, `cmd <command>`, `gap <text>`), ignores every other prefix, reads set letters as an open list, prints `cmd` lines unfilled and never runs them; a missing or failing selector prints `scope: unknown (<reason>)` and never raises. `--value-change` when a path under data/, config/ or content/ changed, or a src module- or class-level literal constant changed AND the route is already R3 (owner #1045 7575476399, 7575481038: a changed src constant is an info reason only, never a trigger). The literal-constant detector is new AST code (about 50 lines, the `literals()` shape from the v1 AC2 read). About 130 code, 120 test lines (fake selector output including `K` lines and an unseen letter).
8. **implement-ticket.js** (B, plan only). The data file already holds each route's `phases`; the workflow would read the route's phase list instead of `tier` (Scope would set `route`; R0/R1 skip Investigate, Plan and Review as hotfix does; R2 folds the investigation into the plan). This is design-level, not mechanical: it changes what the pipeline asks of every seat (which phases run, what artifacts exist), so it goes to the lead and owner with exact text before any edit (AC8). No workflow edit in A or B until then. The seats that hand-orchestrate already follow the route's artifact rule through item 4.
9. **Trigger set** (A). `delivery_routes.yaml`: replace `switches: {r3_mechanisms, r3_test_weakening}` with `triggers: {parity_symbol_pair: r3, mechanisms: r2, test_weakening: r2, new_public_symbol: r2, src_constants: info}` (levels `r3`, `r2`, `info`); `route_select.py` `load_config` requires the keys, `mechanism_reasons`, `weakening_reasons` and the parity `::` pair read their level from it (the pair is R3 where v1 prints it as info); the src-constant trigger stays info. About 70 code lines; tests: the v1 switch tests are rewritten per level (about 60). The pins below move.

## Pins the trigger-set change moves (fixture and shares)
`test_the_replay_fixture_shares` pins R0 16.5, R1 53.6, R2 12.9, R3 17.0 (±1) on 923 rows. The fixture lacks the `::`, mechanisms and weakening flags, so the test as it stands would not move. To pin the v2 set the fixture gains three per-row booleans (copied from the stored v1 AC2 rows) and the test applies the levels; the generator is a one-off on an evidence branch, as for v1 (a run, decided by the planner). Expected from-to (grep count over the stored rows, see the investigation): R0 16.5 → 16.5; R1 53.6 → 47.7; R2 12.9 → 15.6; R3 17.0 → 20.3; R3 among the 245 src PRs 54.7 → 66.9. New pins would be those figures, tolerance ±1. The other pins are unchanged: `test_v1_ships_with_the_mechanisms_switch_off` and `test_v1_ships_with_the_weakening_switch_off` are replaced by tests that the shipped levels are r2, r2, r3.

## What v2 saves in hours (honest reading of out_v2.txt)
Median PR over #1083-#1088: wall 57.0 h = local_work 4.2 + ci 0.3 + owner_wait 12.6 + measurement 5.6 + lead_record 0.5 + idle 23.3 (the buckets are heuristic except ci and owner_wait). v2 can only change local work, and a part of measurement:
- **Staging artifacts (item 4):** R0 and R1 skip investigation, plan and test_plan. By the replay, about 64% of PRs are R0 or R1 (16.5% + 47.7% under v2). Writing and reviewing the three artifacts is roughly 0.5-1 h of a standard ticket's local work (an estimate, not measured: no timestamp separates it).
- **Test scope (item 7):** the selector prints the scope instead of each seat deriving it by hand and grepping; a few tens of minutes per ticket, also an estimate.
- So at most about 0.3-0.6 h per median PR (0.64 x 0.5-1 h), i.e. about 7-14% of the 4.2 h local work and about 1% of the 57 h wall time. A narrower scope may shorten host runs, but the 5.6 h measurement bucket is mostly slot queueing, which v2 does not change.
- **Not changed by v2:** idle 23.3 h and owner_wait 12.6 h, which are waiting for people and approvals; ci 0.3 h; lead_record 0.5 h. The owner's rule change of 2026-12-10 (#1045 7580614369: runs, pushes and pins no longer need records or owner answers) is what attacks owner_wait and lead_record, not this ticket, and it is not counted here.
- What v2 does buy: a declared route that is checked (route_consistent), re-route signals, and per-route figures, so the next measurement can say per route what the routes saved.

## Order and risk
PR A first (data and checks), PR B after. The replay re-pin is the only test-expectation change. `route_select.py` grows to about 900 lines in B (selector parsing and constant detector); if that is too long it splits to a `route_scope.py` module (Q8). Reviewed docs and the workflow edit are owner/lead asks with exact text after review.

## Open questions
- **Q1** Cut-off for required fields: proposal, the date PR A merges, set as the constant in that PR (2026-12-14 placeholder).
- **Q2** route_consistent report-only or blocking: v1 has no declared-versus-computed data (the field does not exist yet), so there is no basis to block. Proposal: a condition that returns FAIL for a lighter declaration but is listed as an advisory in the precheck (reported, never blocking) for 2-4 weeks; blocking is v3.
- **Q3** Where the route comes from for staging: the ticket's `## Route`; tickets without the field fall back to their tier. Agreed?
- **Q4** `route` on the run and closure records: add the key through `record_hand_orchestrated_closure.py` and `record_run.py` (a monitoring-schema addition), or read the ticket's field at report time (misses runs whose ticket is gone)? Proposal: record it, with `(no route)` for old runs.
- **Q5** Item 8 changes what the pipeline asks of seats; proposal: lead and owner approve exact text before any workflow edit. Is that the path you want?
- **Q6** `## Tier` derived check: reported mismatch (proposal) or a FAIL?
- **Q7** The fixture needs three per-row flags to pin the v2 set: a one-off generator run on an evidence branch (planner decides under the new rules).
- **Q8** If `route_select.py` passes about 900 lines, split the selector parsing into its own module (`route_scope.py`) in B?

## Rulings after review (agent-working-planner-u24, 2026-12-10) -- these replace the open questions above
Scope is PR A only: items 1, 2, 4, 9. Q1 required-from = PR A's merge date. Q2 advisory only. Q3 the ticket's `## Route`, tier as fallback. Q4 (follow-up) read tickets at report time. Q5 the workflow edit is design-level, in the follow-up. Q6 the derived-tier mismatch is reported, not FAIL. Q7 no one-off generator: the replay fixture test keeps the path and size triggers; the new levels get unit tests; the two "ships switched off" tests become "ships with levels r3/r2/r2" (a planner decision, reason in the ticket); the measured from-to shares go in the ticket. Q8 fine.
