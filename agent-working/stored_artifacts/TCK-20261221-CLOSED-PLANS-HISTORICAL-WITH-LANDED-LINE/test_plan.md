---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE
artifact_type: test_plan
tags: [process-improvement]
---

# Test plan

Written at close.

- `tests/tools/test_historical_doc_edits.py`: non-Landed edit listed (positive control); Landed-only edit silent; active doc and the marking commit silent; exit 0 for a finding and for a bad ref.
- `tests/tools/test_doc_classification_list.py`: a historical doc shows 0 dead paths, an active doc with the same text still counts.
- `tests/tools/test_doc_drift.py`: a historical plan with a dead path is excluded as `historical-status`; the same text in an active plan is flagged.
- Existing: `tests/tools/test_docs_search.py` (historical-status class), `tests/tools/test_add_frontmatter_live.py`, frontmatter validation of the edited docs.
