---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
artifact_type: plan
tags: [process-improvement]
---

# Plan (stage B)

1. `git rm --cached` the 5 views; .gitignore block.
2. Replace the three equality tests and the verification view's `--check` on the committed file with structural tests in test_mechanism_views_build.py (every mechanism id or system name listed) plus a broken-registry control; make-target tests use `make -n` so no test writes a view into the tree.
3. test.yml: drop `make mechanism-registry-html-check` (it compared the committed copy; no new gate replaces it). route_scope.py: drop the priority view `--check`.
4. mechanism-views.yml header, Makefile help line, one doc line, and the make command beside the HTML page's two sibling links.

Rollback: re-track the 5 files from the parent commit, remove the .gitignore block, restore the equality tests and the two CI lines.
