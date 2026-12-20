---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT
phase: open
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Test plan (tests/tools, no src import; scratch queue roots under tmp_path; no hard-coded agent-working roots)

- **sha table (AC1):** every vendored file hashes to `SHA256SUMS`; the table lists all 9; `install` refuses a changed copy and a changed destination without `--force`.
- **dry run (AC1):** installed `host_runner.sh --dry-run` on a scratch root ends `ended 0` (queued through host_ask/host_approve of the vendored copy). Needs a git repo with origin/main at `HQ_REPO`; if that path is absent on the test host, the case skips with a reason (it hard-codes a host path); run under a host slot.
- **concurrency:** N Python approvals racing a real `host_runner.sh` claim loop and `host_ask.sh` appends on one scratch queue; afterwards the ledger has the header, every row has exactly 14 columns (the check at `host_runner.sh:78`), no lost update, and `hq_line` parses every row.
- **format identity:** a Python `set_status` on a fixture row equals the bash `hq_set_unlocked` result byte for byte.
- **refusals (AC2):** planner path refuses a kit without MemoryMax, without a timeout, with timeout > 60 min, while a measure job is asked/approved/running, from a `per_ticket` role, with a missing or unreadable binding (and does not fall back to `SEAT`), a measure-class kit by a non-rpg-planner approver, an rpg-lane kit.
- **approval split:** plain pytest kit approved by its own planner; testing kit #1/#3 by testing-planner; kit #2 and measure-reading stages only by rpg-planner.
- **standing (AC3):** a job matching wrapper sha and roots is claimed; a path outside the roots is refused; expired approval refused; a measure ask pending refuses; wrapper calling rpg_measure/SimQ/`*_spy` goes to rpg-planner.
- **prune (AC4):** skips keep-marked, pre-port (no ext row), open-ticket, PR-cited and under-14-day folders; prunes a closed non-measure one, logs id and size, touches only `host_runs/<id>`; ext rows follow the ledger.
- **ext.tsv:** schema line present, v5 scripts leave it untouched in the concurrency run, key is the job id.
- **wait:** `--max-wait` maps exit 3 to `waiting_host` with the qNN and console path.
- **no host path:** the new Python/yaml files contain no `/mnt/` literal (vendored v5 excluded).
Gates before close: touched tests, tests naming the changed modules, `generate_registry.py --check`, ruff/mypy on the new modules.
