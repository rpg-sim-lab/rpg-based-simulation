---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY
artifact_type: investigation
tags: [delivery, process-improvement]
---

# Investigation: delivery route selection, report-only

Base: origin/main a1b596a52. Inputs: route_design_v2.md (sha 5dec0661), route_replay.py (bfbff336), recompute.py (b61b28fa), replay rows and history data under /mnt/data2/tmp-u24/. All counts below are offline reads of those files and of the tree at the base; no src import, no pytest.

## Findings
1. **Parity citations come in two symbol forms.** Of 2342 non-empty `v2_evidence` strings, only 8 use the literal `path (`sym`)` shape. The replay's real rule is: every backticked identifier in the text after a src path, up to the next src path (359 path/symbol pairs over about 72 files). `path::Class.method` citations are NOT read by the replay (it treats them as file-only): 169 further pairs, 93 files that have no backtick citation. Variant B's 18.7% / 56% does not include them.
2. **The mechanisms trigger moves the shares a lot.** `registries/mechanisms.yaml` binds 260 `implemented_by` entries. Applying today's bindings to the replay rows (an approximation: history had fewer), 46 more PRs reach R3: 173 -> 219 of 923 (18.7% -> 23.7%), and R3 among src PRs goes from 56% to about 74%. The owner accepted 56% (Q2).
3. The replay parsed ledger YAML as raw text; `yaml.safe_load` finds the same pairs plus 7.
4. The replay checks only new-side hunk lines, so deleting a whole cited function is placed at one line and can be missed.
5. src lines in the replay are added + deleted over every `src/` path (history script pr_stats.py); the src file count is `src/**.py`.
6. The replay's R0 also holds top-level `*.md`; the ticket's R0 list does not. Effect on history: 1 PR.
7. `tools/test_architecture/impact_report.py` has no `--route` option yet (testing-planner's). The router does not call it.
8. `pr_render` unit tests use a FakeRunner that raises on an unknown command, and one test pins `## Behaviour change` at exactly 3 lines for one ticket; a test pins the template's section order, caps and optional list.
9. `post_close_check.main` always returns 0; it already computes the merge base and the changed list, and the job checks out with full history.

## Docs Requiring Update
- None. delivery_process.md, CLAUDE.md and implement-ticket.js text are each a separate owner ask (ticket, Out of Scope).
