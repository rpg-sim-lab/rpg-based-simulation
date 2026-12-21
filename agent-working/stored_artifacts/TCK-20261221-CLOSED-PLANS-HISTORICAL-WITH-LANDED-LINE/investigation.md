---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE
artifact_type: investigation
tags: [process-improvement]
---

# Investigation

Written at close (hand-orchestrated build; the findings below were gathered while building).

## Which tools already skip a historical doc

- `tools/gate_checks/docs_search.py`: `exclusion_reason` returns `historical-status` for `historical` and `superseded` (existing test `test_each_exclusion_class_is_excluded_with_its_reason`). `doc_staleness_check.py` reads through it. No change needed.
- `tools/gate_checks/doc_drift.py`, both modes: calls `docs_search.exclusion_reason`, so a historical doc is excluded. It had no test for that class; one is added (`test_a_historical_plan_with_a_dead_path_is_skipped`).
- `tools/search/doc_classification_list.py` (the dead-path count): did not skip. Now a historical doc shows 0 dead paths; test added.
- `planning_doc_staleness_check.py` reads `status: idea` only; not affected.

## Readers of `docs/compliance/checklist.md`

`CLAUDE.md` (line cites it), `docs/testing/regression_policy.md` (triage step 2 and a rule), `docs/guides/testing.md`, `docs/testing/requirement_traceability.md`, `docs/plans/rpg_design_roadmap/rpg_spatial_index_hardening_plan.md` (a plan, left as is), `docs/architecture/doc_topic_map.md` (a map, left as is), parity ledger entries (prose citations), and `tests/tools/test_add_frontmatter_live.py` (reads `layer` only). The first four now point at the parity ledger.

## Candidate list (not marked; owners OK first)

The `plan-lifecycle` signal of `python3 tools/gate_checks/doc_drift.py --mode detect --ref HEAD` (an active plan whose cited tickets are all in `tickets/done/`): 72 files, 71 outside `docs/plans/archive/`. It means "possibly landed", never "landed". The full list is in `candidates.md` beside this file.
