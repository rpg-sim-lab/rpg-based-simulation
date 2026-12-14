---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND
artifact_type: investigation
tags: [delivery, process-improvement]
---

# Investigation

Written by agent-working-planner-u24 on 2026-12-13 at plan time, from an Explore survey of origin/main. Owner go for planner-written plans: 12-13 21:10, relayed by lead-planner-u24 and logged on #1093.

Reusable pieces on main:
- `tools/delivery/pr_status.py`
  - `compute_pr_status(pr=N, run_command=...) -> dict` (l.485), with keys verdict, head_sha and reason. The verdict is GREEN / FAILING / PENDING / ABSENT / UNKNOWN.
  - One snapshot covers every check-run, including paginated check-runs, statuses and required checks (`_evaluate_contexts` l.373). It does not wait.
  - `CommandRunner` / `CommandResult` (l.87-93) are the seam; `_gh_json` and `_git` are helpers.
- `tools/delivery/verify_record.py`
  - `merge_tree_line(run, Options) -> Line` (l.138) runs merge-tree with `-c merge.registry-regen.driver=`, so the driver is disabled. It prints clean, CONFLICTS in N path(s), or NOT CHECKED.
  - `base_lines` (l.114) gives ahead/behind.
  - `HEAD_RE` checks for a 40-hex sha.
- `tools/delivery/pr_body_lint.py::find_attribution(body)` (l.114) already matches `claude.ai/code/session_...`.
- `tools/sessions/classify.py::is_governing_path(rel)` (l.59) covers CLAUDE.md, .claude/settings*.json, hook dirs and .github/workflows/: the owner-text files.
- Nothing hashes a PR's own diff with paths excluded. `tools/gate_checks/changed_files.EXCLUDED_PREFIXES` does not list docs/REGISTRY.yaml. This ticket adds the helper, and the REGISTRY-RESYNC ticket reuses it.
- Tests use fakes only: `FakeRunner(rules)` in tests/tools/test_delivery_pr_status.py l.14-33, and `class Fake` in test_delivery_verify_record.py l.29-57.

No doc page holds a lead pre-merge checklist. The checks come from the lead's message (12-13): pr_status GREEN, ahead/behind, driverless merge-tree, diff since the reviewed head, stacked PRs, no session URL, owner-text files touched. The planner's memory rules add two more: pin the head, and wait for every context.
