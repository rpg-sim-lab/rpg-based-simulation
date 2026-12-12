---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY
phase: done
date: 2026-12-08
tags: [delivery, process-improvement]
---

# TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY

## Title
Tickets declare their route, estimate and escape source, and the close checks the declared route against the computed one

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
This is delivery routes v2 (owner direction #1045 7505730069, adopted at 7506452892). It waits for TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY to merge. Design: `/mnt/data2/tmp-u24/delivery_routes/route_design_v2.md` sha256 5dec0661…85d5, §1 and §4. Filed by agent-working-planner-u24 on 2026-12-08.

## Scope
**Scope split (planner ruling 2026-12-10): this PR does items 1, 2, 4 and 9 only.** Items 3 (re-route signal), 5 (path_report), 6 (roster), 7 (selector call) and 8 (implement-ticket.js) move to a follow-up ticket filed by agent-working-planner-u24, because at an estimated 0.3-0.6 h per PR they are not worth about 590 lines now.

1. **Ticket body fields**, validated by `tools/ticket_field_values.py`:
   - `## Route`: R0, R1, R2 or R3.
   - `## Estimate`: files, a src line band and layers.
   - `## Escape Of`: optional; `TCK-… / #PR` of the change a defect escaped from.

   Fields are optional on tickets dated before this lands. `## Tier` stays and is checked as derived: R0/R1 → hotfix, R2/R3 → standard.
2. **`route_consistent`** in `done_checker_static.py`. The declared `## Route` must be ≥ `route_select.py`'s computed route for the ticket's commits. A lighter declaration fails. Report-only or blocking is decided at plan time, with the lead, from v1's data.
3. **Re-route signal.** The computed route is heavier than declared, or the diff exceeds 2x the estimate's src lines or files. It shows as:
   - a `route_select --expect` result;
   - a line in `pre_push_advisory_hook.py` (advisory).
4. **Staging artifacts become route-dependent** in done_checker: required from R2 up. For R2, plan.md and test_plan.md, with the investigation folded into the plan.
5. **path_report.py** reads per route (keyed by `## Route` via the closure record's path_reason or a new field), and counts `## Escape Of` per route.
6. **Roster ownership (lead ruling 2026-12-08).** In `registries/session_roles.yaml`, add owns globs to agent-working's entry, then regenerate the role cards:
   - `tools/ticket_field_values.py` and `tools/validate_frontmatter.py`;
   - the sibling top-level ticket validators `tools/tag_registry.py`, `tools/layer_registry.py` and `tools/working_log_writer.py`;
   - `tools/generate_registry.py`, the same tool family as the REGISTRY loader, cache and merge driver this track owns; the R0 route runs its `--check` (lead ruling 2026-12-08).

   All six route as unowned today (`python -m tools.sessions.route`, executed 2026-12-08). Review sees the roster diff in this PR.
7. **Test scope from testing-planner's selector** (TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE; interface from testing-planner, 2026-12-08). route_select prints the local test scope by calling `python -m tools.test_architecture.impact_report --route r<n> --format paths --paths <changed…> [--value-change]` (PR #1086, head 7e721969e), with the route lower-cased (r0-r3, no other names; the two flags require each other) and route_select's own changed-file list passed as `--paths`. `cmd` lines carry `<changed-file>`/`<out-dir>` placeholders, which route_select prints unfilled. `#` lines also carry counts per set, which are informational. Since cut v2, bookkeeping paths (agent-monitoring data/**, docs/REGISTRY.yaml) name no tests, and ticket/staging paths name only their own file. It parses by line prefix, never by position:
   - `# step 0` and `# route`;
   - `test <path>  [sets]`;
   - `cmd <command>`;
   - `gap <text>`.

   Other prefixes are ignored: `changed`, `note`, and any other `#` comment, including r3's `# full-path: …` comment (selector e179daead; earlier 029c93423 printed a bare `full-path:` line). The `# route rN` line carries the pass rule after `;`, so the route is the first token after `# route`. Set letters are read as an open list, never a fixed enum. They include D (r2 domain dirs) and K: since owner #1045 7518204695, r2/r3 print K lines for tests/mechanic_scenarios and tests/integration when the change touches src/engine, src/domains, src/kernel or src/observability. The selector's T commands run in its own venv (path from platform-planner-u24); route_select only prints the `cmd` lines and never picks the interpreter itself.

   **Value change (lead clarification #1045 7506642565).** route_select passes `--value-change` to the selector when the change is a value or tuning change:
   - a data/, config/ or content/ path (the selector also fires on these itself);
   - or a changed module-level literal constant in src/ (AST, base vs head: a module- or class-level `NAME = <number|str|tuple/list/dict of literals>` whose value differs). This is a new detector.

   **Decided (owner #1045 7575476399, 7575481038): no src-constants trigger.** Tuning values live in data/, which already routes R3. A changed src literal constant prints as an info reason only, and sets `--value-change` only when the route is already R3.
   **Line shape and run contract (testing-planner, coded e179daead, final sha after its main merge).**
   - Whole trees print as `test tests/mechanic_scenarios  [K]`, with no trailing slash and letters K or F. The path field is a file or a directory.
   - Only `cmd` lines are run, each to its own output. Pass means every cmd has rc 0 and a summary line. `test` lines record what was picked and why; route_select prints them and never runs them.
   - pytest cmds come one per CI lane group. T and tests/codebase cmds carry `PATH=<venv>/bin:$PATH <python> -m …` from ROUTE_SCOPE_PYTHON. When that variable is unset, they are absent and a `gap selector venv not built: …` line is printed; route_select prints that gap as-is.
   - `--value-change` is accepted on any route but only used for r3.

   A missing or failing selector prints `scope: unknown (<reason>)` and never raises. If testing-planner changes the line format in review, this item follows.
9. **v2 trigger set (owner #1045 7575476399, 7575481038; measured in trigger_table.py a2b48217, out.txt):**
   - parity `::` symbol pairs → R3, ON;
   - mechanisms `implemented_by` → R2 (was an R3 switch, off in v1);
   - test weakening → R2 (was an R3 switch, off in v1);
   - no src-constants trigger.

   The data file gains a per-trigger level (`r3`, `r2`, `info`) in place of the two v1 booleans, and the replay test re-pins the shares under the new set. That re-pin is listed for the owner via the lead before it lands. A non-src code size trigger is a later, optional owner ask, not in this ticket.
8. **implement-ticket.js phase lists from `tools/delivery/delivery_routes.yaml`.** Plan the code here, but the workflow edit itself is an owner ask with exact text, via lead-planner-u24, before it is made.

## Out of Scope
- Blocking escalation (v3, an owner call after 2-4 weeks of data).
- CLAUDE.md and delivery_process.md text (each its own owner ask with exact text).

## Acceptance Criteria
**Applies to this PR: 1, 2, 4 and the trigger-set tests of item 9; criteria 3, 5, 6, 7 and 8 belong to the follow-up ticket.**

1. ticket_field_values accepts the three fields with valid values and rejects invalid ones. Tickets dated before the cut-off are not required to carry them.
2. route_consistent fails a declared route lighter than the computed one and passes an equal or heavier one, with tests.
3. The re-route advisory fires on a fixture diff over 2x its estimate.
4. done_checker requires staging artifacts by route, not tier, with tests for R1 (none) and R2 (plan + test_plan).
5. path_report prints per-route rows and an escape count.
6. `python -m tools.sessions.route` names agent-working for each of the six paths, and the role-card regeneration and route tests pass.
7. route_select's scope output comes from a fake selector in the prefix format: test, cmd and gap lines are parsed, including an unseen set letter (e.g. K); unknown prefixes are ignored; a missing selector gives `scope: unknown`.
8. The implement-ticket.js edit text has gone to the lead as an owner ask (comment id recorded) before any workflow change.
9. Before the S10: the tests/tools files for each changed module, plus the git grep hits, ruff and mypy.

## Related Tickets
- TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY (blocker)
- TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY
- TCK-20261006-PATH-AND-PHASE-REPORT-AND-RETRO
- TCK-20260718-TIER-PRIORITY-CANONICAL-ENUM (ticket_field_values)
- TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE (testing-planner's selector; must merge first)

## Related Docs
- docs/guides/delivery_process.md ("Tier Routing")
- docs/ai/ticket-lifecycle.md

## Related Stored Artifacts
agent-working/staging_artifacts/TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY/ (plan stage).

## Related Code Areas
- tools/ticket_field_values.py
- tools/gate_checks/done_checker_static.py
- tools/delivery/route_select.py, tools/delivery/pre_push_advisory_hook.py
- tools/agent-monitoring/path_report.py
- registries/session_roles.yaml, .claude/agents/ role cards (regenerated)
- .claude/workflows/implement-ticket.js (owner ask first)

## Assumptions / Open Questions
- Whether route_consistent blocks or reports in v2 is decided at plan time from v1's report-only data, with the lead.
- The cut-off date for required fields is set at plan time.
- `tools/ticket_field_values.py` routed as unowned; the lead ruled on 2026-12-08 that agent-working edits it, and Scope 6 adds the owns glob.

## Durable state, lifecycle and clocks
N/A: delivery tooling only.

## Problem
Once v1 names a route, nothing yet ties a ticket to a declared route, checks a seat didn't declare lighter, or records which change a defect escaped from. Without that, the routes can't be held or measured.

## Approach
Add three validated ticket fields, a route_consistent close check, route-dependent staging artifacts and per-route reporting, reusing route_select.py.

## Revert Path
Revert the PR; the fields become ignored text, and done_checker goes back to tier-based artifacts.

## Implementation Notes
- Planner decisions on the PR A judgement calls (2026-12-10): (1) the route_consistent check and the presence check are advisory (WARN in the done checker); the pure functions return FAIL for a lighter declaration, which is what AC2 tests; (2) a `## Tier` that differs from the tier the route derives is an evidence note, never a FAIL; (3) staging, frontmatter and migration checks read the ticket's `## Route` (inprogress/ then done/), with the tier as the fallback; (4) `new_public_symbol` stays hard-coded R2 and is not in the data file; (5) a ticket dated on or after `ROUTE_FIELDS_REQUIRED_FROM` without `## Route` or `## Estimate` shows WARN until the ticket template carries them (the template text is a separate ask); the date is a placeholder for PR A's merge date and is set when it merges.
- Saving (ESTIMATES, not measured). Hours: at most about 0.3-0.6 h per median PR, about 1% of the 57 h wall time (see the plan). Tokens: R0 and R1 are about 64% of PRs (16.5% + 47.7% under the v2 set), and they skip the investigation, plan and test plan and the hand-built test scope, which I guess is 5-15% of an implementer seat's turns on such a ticket (no per-turn trace separates it). Taken on the seats that are not coordination seats only: the lead's 7-day trace puts 56% of cache-read in coordination seats, which PR A does not touch, so the other 44% times that 5-15% times 64% gives about 1.4-4.2% of all tokens at most. Nothing here is measured; the next per-route reading (the follow-up's path_report) is what would measure it.
- Rulings on the plan (agent-working-planner-u24, 2026-12-10): Q1 fields required from PR A's merge date; Q2 route_consistent advisory only, blocking is v3; Q3 staging reads the ticket's `## Route`, tier as fallback; Q4 path_report (follow-up) reads tickets at report time, no schema change; Q5 implement-ticket.js is design-level and goes in the follow-up ticket; Q6 the `## Tier` derived mismatch is reported, not a FAIL; Q7 no one-off fixture generator: the replay fixture test keeps the path and size triggers, the new levels get unit tests (`::` pair R3, mechanisms R2, weakening R2), and the from-to shares are recorded here as the measured effect (R0 16.5 -> 16.5, R1 53.6 -> 47.7, R2 12.9 -> 15.6, R3 17.0 -> 20.3; R3 of the 245 src PRs 54.7 -> 66.9; the 166 PRs that predate mechanisms.yaml make the mechanisms move a floor); Q8 fine.
- Test change decided by the planner under the 2026-12-10 owner rules: the two v1 tests `test_v1_ships_with_the_mechanisms_switch_off` and `test_v1_ships_with_the_weakening_switch_off` become "the shipped levels are r3 for the parity pair and r2 for mechanisms and test weakening". Reason: the owner decided the v2 trigger set (#1045 7575476399, 7575481038), and those two tests pinned the v1 switches that this change removes.

## Test Summary
Result: GREEN at head a8ef0e382 (kit ac_run.sh sha256 dcff4f22…70a7, run 2, 10:15:06Z-10:18:31Z, evidence /mnt/data2/tmp-u24/route_fields/run2/ and ac_console_run2.txt). Run 1 (head eca04863f) was red for four defects of mine, all fixed in a8ef0e382 and kept as evidence: my new test file hard-coded the tickets root (paths guard), REGISTRY.yaml was not regenerated after the ticket moved to inprogress, CLAUDE.md was missing from the mutants archive (M0), and test_delivery_route_select.py was missing from the grep list.
- 30 test files, every one rc 0 with non-empty output (every test file naming a changed module by `git grep` plus the new file, test_delivery_pr_render, test_post_close_check, the paths guard and generate_registry): e.g. delivery_route_select 76 passed, delivery_pr_render 139, post_close_check 95, done_checker_static 189, ticket_field_values 33, route_fields_and_consistency 60, validate_frontmatter 106, generate_registry 71, route_scope 55.
- mypy_gate rc 0, 0 new errors (baseline 1332). Ruff counts, head vs origin/main: done_checker_static 20 vs 17, test_delivery_route_select 136 vs 133 (+3 each), ticket_field_values 2 vs 2, route_select 0 vs 0, the new test file 112; left as is by planner decision (ruff is not a gate on tools/ or tests/, ruling 7521801857; a fix would cost a rerun).
- Mutants M1-M14 (levels, route_consistent comparison and floor, staging by route/tier, R2 file set, cut-off, tier note, bad route value, estimate shape, migration by tier, advisory wiring): all killed over the M0 baseline (169 passed, 0 failing).
- generate_registry --check: in sync (4427 entries). git status before/after unchanged.
- Not done: no push; the replay fixture test is unchanged and still asserts the path and size triggers; follow-up ticket (items 3, 5, 6, 7, 8) is the planner's.

## Files Changed
- tools/delivery/route_select.py, tools/delivery/delivery_routes.yaml: per-trigger levels r3|r2|info replace the two switches.
- tools/ticket_field_values.py: `## Route`, `## Estimate`, `## Escape Of` value and presence checks.
- tools/gate_checks/done_checker_static.py: staging, frontmatter and migration checks follow the route; route_consistent and ticket_route_fields advisories.
- tests/tools/test_delivery_route_select.py (levels), tests/tools/test_route_fields_and_consistency.py (new).
- docs/guides/delivery_process.md (Delivery routes), docs/REGISTRY.yaml (regenerated).
- Ticket, staging artifacts (moved to stored_artifacts), monitoring shards.

## Completion Summary
PR A of router v2 is built and tested: tickets can declare route, estimate and escape source; route_consistent reports a declared route lighter than the computed one (advisory); staging artifacts follow the route; trigger levels are data. Fields become required from the PR's merge date (placeholder 2026-12-14 in ROUTE_FIELDS_REQUIRED_FROM: set it when the PR merges). Docs-search: the one required doc hit (docs/engine/contracts/context_packet_contract.md l.388) cites done_checker_static line numbers for an unrelated comment and states nothing this change alters; delivery_process.md is updated. Mechanism advisory: 0 findings. Limits: route_consistent blocks nothing (v3); mechanisms level is a floor in the replay shares; CLAUDE.md ticket-format text for the new fields is a separate ask; PR B (follow-up ticket) carries items 3, 5, 6, 7, 8.
