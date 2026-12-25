---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE
phase: done
date: 2026-12-21
tags: [process-improvement]
---

# TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE

## Title
No line numbers in durable docs: the rule, a report-only scan, and the living non-RPG docs cleaned

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 18; src 0; layers 1

## Request Summary
Owner #1093 7899328498 (doc fan-out bundle, follows 7899192921; draft and data agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md @1156a33b8). Process-optimization epic TCK-20261219-SEAT-COMMUNICATION-EPIC, 7-step retirement contract #1093 7884291197; report-only, no new blocking gate (D6). Filed by agent-working-planner-u24; status: filed, dispatch after R16. Measured: 43 path-citing prose edits in 40 src PRs; 416 of 723 docs name src paths or code lines. Owner decision 2: RPG docs (Bible, contracts, world_rules) are forward-only now; their bulk cleanup waits for the cognition rework docs.

## Scope
Narrowed by agent-working-planner-u24 on 2026-12-25 (told to lead-planner-u24); the file paths moved to TCK-20261225-NO-FILE-PATHS-IN-NON-RPG-DURABLE-DOCS.
1. Rule text: durable docs name the mechanism id or the code symbol, never a line number; code locations live in registries/mechanisms.yaml implemented_by. Wording in delivery_process.md ("Docs as the review source") and .claude/agents/doc-updater.md (the planner edits that file).
2. A report-only scan lists line references in docs, with counts per doc, and sorts each doc as living, RPG (forward-only) or record.
3. Remove the line references from the LIVING non-RPG docs, keeping file and symbol: about 50 in 10 docs.
4. With a base ref, the scan reports only references that a change ADDS, in living and RPG docs.

Not cleaned, and why: records say what the code looked like at one moment, so their line numbers are evidence. They are the behaviour-change log (intentional_divergences.md), the SimQ matrix results, and dated reports: about 190 of the 240 references. The scan still counts them.

## Out of Scope
File paths in prose (TCK-20261225-NO-FILE-PATHS-IN-NON-RPG-DURABLE-DOCS); records (see Scope); bulk edits of RPG docs (owner decision 2); plans (R16); trackers (parity_ledger v2_evidence/test_path stay).

## Acceptance Criteria
1. Rule wording landed in delivery_process.md and doc-updater.md.
2. Scan with a positive control (a fixture with each line-reference form) and a negative one (a symbol name alone).
3. The scan reports 0 line references in living non-RPG docs; counts per doc before and after in Test Summary; no fact is lost, each removed number leaves the file and a symbol, a section name or a quoted phrase.
4. The forward-only report fires on a fixture that adds a line reference to docs/mechanics, and is silent on untouched and on moved text.
5. The scan always exits 0 and no gate or CI step reads it.

## Related Tickets
TCK-20261225-NO-FILE-PATHS-IN-NON-RPG-DURABLE-DOCS (split off), TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY, TCK-20260920-MECHANISM-REGISTRY-CHANGED-CODE-ADVISORY-AT-CLOSE

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source"), docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (Docs-truth track)

## Related Stored Artifacts
agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md and doc-fanout-2026-12-21/ (measurement)

## Related Code Areas
tools/gate_checks/, .claude/agents/doc-updater.md, docs/guides/delivery_process.md, non-RPG docs/

## Assumptions / Open Questions
Each step follows the 7-step contract (cost, replacement, proof normal/failure, parallel run, no loss, retire, rollback); record each step in Implementation Notes.

## Durable state, lifecycle and clocks
None: docs, tests and report-only checks.

## Problem
Line numbers in prose go stale on any code edit, and nothing shows when a change adds a new one.

## Approach
State the rule once, name symbols in place of line numbers in the living docs, and report new ones without blocking.

## Revert Path
Revert the PR: docs text, one report-only script and its tests.

## Implementation Notes
- Scan: `tools/gate_checks/doc_line_references.py`. `--base` compares from the merge base (plan.md, section 1). No gate, CI step, hook or close command reads it.
- Acceptance criterion 1: the planner added the doc-updater line after the worker's run, because a worker cannot start from a tree whose agent prompts differ from main.
- Claims the code or doc no longer supports (number dropped, sentence left as it was):
  1. `docs/simulation_quality/current_state.md`: "`ActionIntentAdapter.execute()` ... has no production call site anywhere" and "no equivalent line exists for intent execution". `InformationIntentExecutionPhase.execute` calls it, `pipeline.py` runs the `information_intent_execution` phase (`ENABLE_INFORMATION_INTENT_EXECUTION`, default OFF), and `tactical_objective.py` calls it too.
  2. `docs/agent-monitoring/schema.md`: named 79 identical rows in `2026-W36/tools.jsonl`. A count by the planner finds 76, at the stated offset of 409; the sentence now says 76.
  3. (1 and 3 were sent to rpg-planner, who owns those docs.) `docs/simulation_quality/quality_scoring_contract.md` section 7.6, World row: names `trauma_accumulation_broken` as a WORLD check; section 7.2.1 lists it as a deleted row.
- Not caught by the scan's forms and left in place: `.gitignore:N` and `Makefile:N` references in `docs/guidelines/artifact_retention_classification.md` and `docs/guidelines/agent_working_environment.md`. `tests/docs/test_artifact_retention_classification_doc.py` asserts some of them as evidence tokens.

## Test Summary
- Line references in living non-RPG docs: 49 in 10 docs before, 0 after (per doc in investigation.md). RPG 290 in 39 docs and records 191 in 4 docs, unchanged.
- `tests/tools/test_doc_line_references.py`: 36 passed.
- One light run of 28 files, 1127 passed and 1 xfailed: under `tests/tools`, `test_` + `doc_line_references`, `historical_doc_edits`, `agent_working_paths_guard`, `add_frontmatter_live`, `architecture_reviewer_design_fit`, `ci_no_code_skip`, `context_search_hook`, `current_run_sidecar_orchestrator`, `delivery_ci_lanes`, `delivery_ci_triage_classifier`, `delivery_pr_render`, `doc_staleness_check`, `done_checker_static`, `gate_cli`, `observability_skill_content`, `phase_prompts_gate_preconditions`, `post_close_check`, `query`, `record_run`, `retrieval_baseline_metrics`, `retrieval_events`, `session_card_citations`, `shadow_packet_call_site`, `simq_dev_skill_content`, `test_workflow_agent_prose`, `validate_frontmatter`, `workflow_meta_conformance`, `workflow_timestamp_capture`.
- Host job q670 at b28f86473: `tests/docs`, the doc-updater prompt tests, the path guard and the mutation-baseline records: 252 passed, 2 skipped, 1 xfailed, 1 failed. The failure is `test_three_existing_ownership_docs_unmodified`, which runs `git diff HEAD` and found no git history in the scratch copy; the same comparison in the worktree shows the three docs untouched. ruff on the two new files: clean.

## Files Changed
- `tools/gate_checks/doc_line_references.py`, `tests/tools/test_doc_line_references.py` (new)
- `docs/guides/delivery_process.md` and `.claude/agents/doc-updater.md` (rule text)
- The ten living docs listed in investigation.md
- This ticket, plan.md, investigation.md

## Completion Summary
The rule "name the symbol, never the line number" is written in delivery_process.md and in the doc-updater prompt. A report-only scan lists line references and, with a base ref, the ones a change adds. The ten living non-RPG docs went from 49 line references to 0; records and RPG docs keep theirs. File paths moved to TCK-20261225-NO-FILE-PATHS-IN-NON-RPG-DURABLE-DOCS.
