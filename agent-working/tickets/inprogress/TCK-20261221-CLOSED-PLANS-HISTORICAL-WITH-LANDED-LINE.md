---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE
phase: inprogress
date: 2026-12-21
tags: [process-improvement]
---

# TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE

## Title
R16: closed plans get status historical plus a Landed line, drift checks skip them; compliance/checklist.md goes historical

## Status
INPROGRESS

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Owner #1093 7899328498 (doc fan-out bundle, follows 7899192921; draft and data agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md @1156a33b8). Process-optimization epic TCK-20261219-SEAT-COMMUNICATION-EPIC, 7-step retirement contract #1093 7884291197; report-only, no new blocking gate (D6). Filed by agent-working-planner-u24; status: filed, dispatch after R15. Measured: 130 plan files hold 2,372 path/line occurrences; #1185 edited m1_kernel_spec_items_2_6.md only because a deleted file was named in it.

## Scope
1. Convention: a plan whose work landed gets frontmatter `status: historical` and one `Landed:` line (PR/ticket ids and the home doc ids). After that it is edited only on that line.
2. The dead-path / drift / docs-search reports skip `status: historical` docs (report-only; name each tool changed).
3. A report-only check lists edits to a historical doc other than its Landed line (positive control).
4. docs/compliance/checklist.md -> status historical with a pointer to docs/parity_ledger/ (owner decision 3); update the CLAUDE.md line that cites it (Authoritative Mechanics Rule area: "docs/compliance/checklist.md + gap_analysis.md") in the same PR; lead checks the wording at merge.
5. Marking: each plan's owning planner OKs its plans before the status change (M1/systemic plans = rpg-planner). This ticket marks only plans whose owner OK is recorded in Implementation Notes; the list of candidates goes to the owners.
6. delivery_process.md "update related docs": historical plans excluded. rules_in_force row text to lead-planner-u24.

## Out of Scope
Rewriting plan prose; deleting plans; RPG Bible/contract text (forward-only, owner decision 2).

## Acceptance Criteria
1. Convention written in docs/guidelines/frontmatter_schema.md (or delivery_process.md) with the Landed line form.
2. Each drift tool skips historical docs; a test per tool with a historical fixture.
3. The historical-edit report lists a non-Landed edit and stays silent on a Landed-line edit.
4. checklist.md historical with the parity-ledger pointer; CLAUDE.md line updated.
5. Every plan marked has its owner's OK recorded.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY, TCK-20260920-MECHANISM-REGISTRY-CHANGED-CODE-ADVISORY-AT-CLOSE

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source"), docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (Docs-truth track)

## Related Stored Artifacts
agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md and doc-fanout-2026-12-21/ (measurement)

## Related Code Areas
tools/gate_checks/, tools/search/, docs/guidelines/frontmatter_schema.md, docs/guides/delivery_process.md, docs/compliance/checklist.md, CLAUDE.md (one line)

## Assumptions / Open Questions
Each step follows the 7-step contract (cost, replacement, proof normal/failure, parallel run, no loss, retire, rollback); record each step in Implementation Notes.

## Durable state, lifecycle and clocks
None: docs, tests and report-only checks.

## Problem
Closed plans keep being edited to fix drifting paths, and they dominate the path-citation count.

## Approach
Freeze them with a status and a Landed pointer; make the checks skip them.

## Revert Path
Set status back to active; remove the skip.

## Implementation Notes
Built 2026-12-21 on branch agent-working-closed-plans-historical (owner #1093 7899328498). 7-step contract per step: (1) cost, 130 plan files with 2,372 path/line occurrences (the ticket); (2) replacement, status historical plus one Landed line (docs/guidelines/frontmatter_schema.md, Closed plans); (3) proof, normal and failure: tests/tools/test_historical_doc_edits.py (a non-Landed edit is listed, a Landed-only edit is silent), a historical plan with a dead path is skipped by doc_drift and doc_classification_list; (4) parallel run: nothing deleted, plans stay searchable, only the checklist is marked in this PR; (5) no loss: the checklist's home is docs/parity_ledger/, and the three testing docs that said to update the checklist now point at the ledger; (6) retire: delivery_process.md docs step now says a closed plan is never edited for drift; (7) rollback: set status back to active. Tools: docs_search.py and doc_drift.py already skipped historical docs (tests added for doc_drift); doc_classification_list.py now skips them; new report-only historical_doc_edits.py. Scope 4: CLAUDE.md line 315 old: `- \`docs/compliance/checklist.md\` + \`gap_analysis.md\` — Compliance tracking`; new: `- \`docs/compliance/gap_analysis.md\` — Compliance tracking; \`docs/compliance/checklist.md\` is historical, the live ledger is \`docs/parity_ledger/\``. Scope 5: candidate list (72 files, folders and owners) in the staging artifact candidates.md, sent to agent-working-planner-u24; no plan beyond the checklist is marked; owner OKs are recorded below when they arrive.

## Test Summary

## Files Changed

## Completion Summary
