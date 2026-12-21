---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
artifact_type: plan
tags: [process-improvement]
---

# Plan

Two stages (planner ruling 12-21; owner #1093 7899328498; retire contract step 4, a parallel run before step 3).
Stage A, this PR, closes nothing: reader list (investigation.md); new workflow mechanism-views.yml builds the 5 views and uploads them (report-only; test.yml is testing-planner's, so it is untouched); priority-view test fix; test_mechanism_views_build.py.
Stage B after one week or 3 mechanism PRs: `git rm --cached` the 5 files + .gitignore (as #1171 did for REGISTRY.yaml); equality tests -> generator-runs plus structural checks; test.yml:722 and route_scope.py:64; doc lines; rules_in_force row text to lead-planner-u24. Testing-planner reviews any test.yml edit before the planner does.
Rollback: re-track the 5 files from the parent commit and restore the equality tests.
Written at close of stage A.
