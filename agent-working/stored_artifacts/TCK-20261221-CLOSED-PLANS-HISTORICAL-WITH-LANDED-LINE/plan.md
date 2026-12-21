---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE
artifact_type: plan
tags: [process-improvement]
---

# Plan

Written at close.

1. Convention and Landed form: `docs/guidelines/frontmatter_schema.md` ("Closed plans"); `delivery_process.md` docs step excludes closed plans.
2. Skip: `doc_classification_list.py` (new); `docs_search.py` and `doc_drift.py` already skip (tests added for the latter).
3. Report-only check `tools/gate_checks/historical_doc_edits.py` (always exit 0), with tests.
4. `docs/compliance/checklist.md` historical with a Landed line pointing at `docs/parity_ledger/`; CLAUDE.md line updated (owner #1093 7899328498, decision 3); the three testing docs that told readers to update the checklist point at the ledger.
5. Marking: candidates to the owning planners; this PR marks only the checklist (owner decision 3).
