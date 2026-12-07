---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES
artifact_type: test_plan
tags: [ai, governance]
---

# Test plan: close check condition 5

All in `tests/tools/test_post_close_check.py` using the file's existing temp-tree helpers (T1 `test_t1_reverse_docs_flags_an_undeclared_doc_and_ignores_registry` is the model). No test writes under docs/ of the real repo.

| AC | Test | Positive | Negative |
|---|---|---|---|
| 1 (a) | generated doc accepted | a temp tree with a module-level `_DEFAULT_OUTPUT = ROOT / "docs" / "brainstorm" / "x_view.md"`; changed `docs/brainstorm/x_view.md` passes | a changed `docs/brainstorm/other.md` that no generator names still flags |
| 1 (b) | ride-along (a ticket file deleted in the PR declares nothing; read only if present at head) named in another changed ticket file | doc named in `Files Changed` of a todos/ ticket changed in the same PR passes | same doc named in a ticket file NOT changed in the PR still flags; named in that ticket's `Request Summary` (not an accepted section) still flags |
| 1 (c) | folded form (strict grammar, plan section 2) | the corpus line `docs/plans/agent_infrastructure/: github_delivery_process/plan.md, a.md, and in sub/: b.md` covers docs/plans/agent_infrastructure/github_delivery_process/plan.md, .../a.md and .../sub/b.md | the same line under `## Implementation Notes` covers nothing; a bare `a.md` with no directory token on its line covers nothing; `docs/guides/c.md` not listed still flags |
| 3 | derived list | the test builds a second generator file in the temp tree with a new output and asserts it is picked up without any code edit | a real-tree test: every `*OUTPUT*` docs constant found by an independent regex over `tools/**` (tests are not scanned) is in `generated_docs(REAL_ROOT)`; no test pins content_usage_matrix.md as absent (planner R4: rpg's fix may add a tools/ generator for it, and a pin would turn their PR red here); the gap is stated in the ticket and PR body only; adding a generator whose output the AST rule cannot see makes this fail (mutant check at implement) |
| 4 (T3) | disposition forward | a closing ticket with a valid `## Disposition` is `NA (disposition)` on 5 forward | an invalid Disposition still flags; a non-disposition standard ticket with a missing investigation.md still flags (existing) |
| 5 | header | `HEADER` contains "branch protection" and not "owner practice"; the unchanged sentences are byte-equal to the old header (the old header minus the one sentence is a prefix and suffix of the new one) | regex `\bM1\b` does not match `HEADER`; the existing header-shape tests still pass |

Mutants at implement (killed, listed in the ticket): drop rule (a) subtraction; drop the same-section restriction in (c); drop the "changed in this PR" restriction in (b); drop the disposition branch.

Host: no pytest until rpg-planner's GO; each run single-file or listed files, `-n 1`, busy_gate v4 first. Before any S10: `git grep -l post_close_check -- tests` and run every hit. The replay (AC2) needs its own S9 and a host GO, on an evidence branch kit.


## Grammar v2 tests (written 2026-12-07; #1045 7476557240)
Positives use the real corpus lines: #1015 (docs context mid-line, stops at `. tests:`), #1052 (three lines, 8 named paths), #1026 (every path with an extension; no parity_ledger names, no plans/architecture, no `.json`), #995 (named paths, not `mechanics/03 and 04` or the parity_ledger names), #1057 (v1 unchanged). #1020's line declares nothing. Negatives: bare name without a directory; extensionless names; a parenthesised note's contents; a context ends at `. tests:`; a group ends at `;`; prose with no docs token; the same text under another section declares nothing through `_reverse`. Mutants M14-M24 (rules 2-5, wiring and section scope) in the S9 run; each counts as killed only if its failing set grows over the unmutated baseline.
