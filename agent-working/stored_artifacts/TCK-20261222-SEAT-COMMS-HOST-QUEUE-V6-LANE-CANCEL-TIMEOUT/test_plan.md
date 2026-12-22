---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT
phase: open
date: 2026-12-22
tags: [ai, governance, delivery]
---

# Test plan: host queue v6

All tests under tests/tools, scratch queue root, no live root, no src import (rpg_light.sh eligible). A fake runner = the real v6 `host_runner.sh --dry-run` style loop pointed at a scratch `HOST_QUEUE_DIR`, with sleep/true/kill kits and a small cap (seconds-scale override via test-only env `HQ_CAP_UNIT_SECONDS`, default 60).

| AC | Test |
|---|---|
| AC1 | `test_lane_order`: short row asked after a long row starts first; `test_aging`: 3 shorts + 1 long approved, long starts after exactly 2 shorts. |
| AC2 | `test_cancel_running_kills_group` (child process gone, status cancelled, who/reason/time in audit + last); one test per allowed role (approving planner, rpg-planner, asker); refusal tests for another seat, another domain's planner; `test_cancel_waiting_is_withdraw`. |
| AC3 | `test_timeout_status`, `test_oom_status` (MemoryMax kill, skipped with a reason when `systemd-run --user` is unavailable), `test_no_cap_refused` (runner leaves the row, `approve` for rpg-planner without cap refuses). |
| AC4 | dry run record (one measure kit + one light job) goes in the Test Summary; `test_runner_sources_light_gate`. |
| AC5 | `test_reads_v5_rows` (fixture of v5 rows, all statuses, read by ledger/approve/control); `test_v6_sha_table` (verify, mutate one byte -> InstallError). |
| AC5b | `test_stale_asked_expires` (asked > age: expired, plain job approvable); `test_approved_and_running_still_block`. |
| AC5c | `test_no_host_path_in_v6` (grep), `test_runner_refuses_without_repo_env`, `test_v6_scripts_executable_in_git` (git ls-files -s mode 100755). |
| AC6 | live install is a manual step; evidence recorded in the epic, not a test. |
Plus the existing tests/tools/test_host_queue_*.py and test_session_*.py stay green. Run through the queue or rpg_light.sh after rpg-planner's GO.
