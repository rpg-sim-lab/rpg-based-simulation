---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE
artifact_type: plan
date: 2026-12-25
tags: [process-improvement]
---

# Plan

Written by agent-working-planner-u24. Decisions are fixed; helper names and wording are yours.

## 1. The scan
New `tools/gate_checks/doc_line_references.py`, shaped like `historical_doc_edits.py` beside it: git and file reads only, exit status always 0, a failure prints `MARKER:{"error": ...}`. Reuse the frontmatter status reader and the excluded classes of `docs_search.py`; do not copy them.
- **Forms found:** `name.ext:N` with ranges and lists (`x.py:12`, `x.py:12-40`, `x.py:37,52`; extensions py, md, yaml, yml, json, jsonl, js, ts, tsx, sh, toml), `#L12` and `#L12-L40`, `L12-L40` and `L12-40`, and the words `line 12`, `lines 12-40`, `lines 12 to 40`, `line ~12`. A bare `L4` is not a reference: it is also the name of a layer or level.
- **Not read:** fenced code blocks, because they hold examples and data.
- **Three groups:**
  - record: a path or status class that `docs_search.py` excludes; a file name ending in a date; and a short named constant with a one-line reason each: `docs/guidelines/intentional_divergences.md`, `docs/simulation_quality/eval_matrix_results.md`.
  - RPG, forward-only: `docs/mechanics/`, `docs/engine/`, `docs/core/`, `docs/world_rules/`, `docs/combat/`, `docs/strategy/`.
  - living: every other `.md` in `docs/guides/`, `docs/observability/`, `docs/simulation_quality/`, `docs/agent-monitoring/`, `docs/testing/`, `docs/guidelines/`. Docs outside all these folders are not scanned.
- **No arguments:** count per doc, living docs with each reference and its place, the other two groups with counts only.
- **`--base <ref>` (with `--head`, default HEAD):** only references a change adds, in living and RPG docs. Compare how often each reference text occurs in the doc at base and at head, and report the surplus, so moved or untouched text is silent. A new doc is all surplus.

Built as planned, with one refinement: the "base" side of `--base` is the merge base of the base ref and head, so a reference the base branch removed after the branch point is not reported as added.

## 2. The rule text
In `docs/guides/delivery_process.md`, "Docs as the review source", after the docs step: a paragraph of at most five lines. Durable docs name the mechanism id or the code symbol, never a line number; where code lives is held by `implemented_by` in the mechanism registry; records (dated reports, results, the behaviour-change log) keep theirs; the command with `--base origin/main` lists what a change adds, report-only. The planner writes the matching line in the doc-updater prompt; do not edit `.claude/`.

## 3. The living docs
Remove every line reference the scan finds in the living group. Open the code or doc at the reference first and name the function, class, constant, section heading or a short quoted phrase in its place.
- If the symbol is already named beside the number, only drop the number.
- If the code no longer holds what the sentence claims, do not repair the claim: drop the number, and list the doc, the sentence and what you found in the ticket's Implementation Notes.
- Change nothing else in these docs. No score, formula, count or verdict changes.
- `docs/agent-monitoring/schema.md` has one inside a JSON example; leave it.

## 4. Artifacts
Fill `investigation.md` with one row per living doc: references before, after, and any stale claim found.
