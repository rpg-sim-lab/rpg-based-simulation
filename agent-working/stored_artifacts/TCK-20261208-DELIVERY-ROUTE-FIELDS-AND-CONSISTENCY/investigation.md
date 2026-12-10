---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY
artifact_type: investigation
tags: [delivery, process-improvement]
---

# Investigation: delivery routes v2 (fields, consistency, staging by route, trigger set)

## Context scan
- `search_docs` ("delivery route fields Route Estimate Escape Of route_consistent ..."): the v1 router investigation and `docs/guides/delivery_process.md` "Delivery routes (report-only, v1)", which v1 added; nothing for v2.
- `graphify query` (done_checker_static, staging artifacts, ticket_field_values, path_report, route_select): the five modules below.
- Read: the ticket, `tools/delivery/route_select.py` (v1, merged #1088), `tools/delivery/delivery_routes.yaml`, `registries/session_roles.yaml` layout, `.claude/workflows/implement-ticket.js` tier handling, `/mnt/data2/tmp-u24/delivery_routes/trigger_table/out.txt`, `/mnt/data2/tmp-u24/process_timing/out_v2.txt`.

## What each scope item touches
| Item | Where | Today |
|---|---|---|
| 1 fields | `tools/ticket_field_values.py` (292 lines): `check_body_field_enum(body, field, valid)` at l.222 and `check_ticket_field_values(ticket_path)` at l.238; date cut-off pattern already used for `LIFECYCLE_SECTION_REQUIRED_FROM` and `PR_FIELDS_REQUIRED_FROM` | enums for `## Tier`, `## Status`, `## Priority`; required-from dates exist as constants |
| 2 route_consistent | `tools/gate_checks/done_checker_static.py` (1726 lines): checks listed in `run_static_precheck` (l.1039) | no route notion |
| 3 re-route signal | `route_select.py --expect` exists (exit 3 when heavier); `tools/delivery/pre_push_advisory_hook.py` (361 lines) holds advisory checks A-H, each a function returning a list of messages | no estimate input |
| 4 staging by route | `check_staging_artifacts_complete(ticket_id, tier)` l.233 (hotfix = NA); `check_frontmatter...` l.474 and the tags check l.1075 also branch on `tier == "hotfix"` | keyed on tier |
| 5 path_report | `tools/agent-monitoring/path_report.py` (189 lines): groups runs by `tier` and `execution_mode`; `path_record.py` holds the run fields | no route key |
| 6 roster | `registries/session_roles.yaml` (563 lines): domain `owns` globs, generated role cards via `tools/sessions/generate_agents.py` | the six paths route as unowned |
| 7 selector call | `tools/test_architecture/impact_report.py --route r0..r3 --format paths` exists (PR #1086) | not called by route_select |
| 8 workflow | `.claude/workflows/implement-ticket.js` (2423 lines) reads `tier` (l.26, l.558) and skips Investigate/Plan/Review for hotfix | phase lists hard-coded by tier |
| 9 trigger set | `delivery_routes.yaml` has `switches: {r3_mechanisms, r3_test_weakening}`; `route_select.py` reads them in `mechanism_reasons` and `weakening_reasons`; `path::symbol` parity pairs are an `info` reason | two booleans |

## Replay: what the trigger-set change moves (executed read of stored rows, grep only)
The fixture test `test_the_replay_fixture_shares` routes 923 stored PRs with path, size and the stored parity flag only; it does not carry the `::`, mechanisms or weakening flags. The per-PR rows from the v1 AC2 read (`/mnt/data2/tmp-u24/delivery_routes/ac2_out/rows.jsonl`, router at ca4be3f84) do. Counting them with grep under the v2 set (`::` pair → R3; mechanisms → R2; test weakening → R2; no constants; new-public-symbol left out because the fixture's own baseline leaves it out):

| route | v1 pin (count, share) | v2 set (count, share) |
|---|---|---|
| R0 | 152, 16.5% | 152, 16.5% |
| R1 | 495, 53.6% | 440, 47.7% |
| R2 | 119, 12.9% | 144, 15.6% |
| R3 | 157, 17.0% | 187, 20.3% |

R3 among the 245 src PRs: 134 (54.7%) → 164 (66.9%). Caveat: 166 PRs predate `registries/mechanisms.yaml`, so their mechanisms flag is false by absence; the move to R2 is a floor for mechanisms.

## Timing facts (process_timing out_v2.txt, 6 PRs #1083-#1088, heuristic buckets)
Median wall 57.0 h: ci 0.3, owner_wait 12.6, measurement 5.6, lead_record 0.5, idle 23.3, local_work 4.2. See the plan for what v2 changes of these.

## Docs Requiring Update
`docs/guides/delivery_process.md` "Delivery routes" (field names, route_consistent, staging by route, the new trigger levels), `CLAUDE.md` Workflow Rule / Tier Routing text, and `docs/ai/ticket-lifecycle.md`: each an owner or lead ask with exact text after the code is reviewed; the implementer edits no doc text. `implement-ticket.js` is Scope 8 (design-level; see the plan).
