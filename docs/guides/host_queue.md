---
status: active
layer: ai
authority: P1
audience: agent
tags: [ai, governance, delivery]
---

# Host queue (v6)

How a seat gets the host slot on u24. The run rule itself is in `delivery_process.md`, "Short path"; this page is what the queue
does with a job once it is asked. Code: `tools/sessions/host_queue/` (vendored scripts in `v6/`, python in the modules beside it);
settings: `registries/host_queue.yaml` (`v6:` block). Ticket: `TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT`.

## What a job carries

- **A cap, always.** Minutes and MB, written at approval into `host_queue_caps.tsv`. rpg-planner names both with `--cap-minutes` and
  `--cap-mem-mb` (no default; refused above 1440 min or 7168 MB). The planner path and a standing approval get 60 min / 2G and may
  ask for less. The runner stops a job that has no cap row at its claim.
- **A lane.** A cap of 15 minutes or less is the short lane. The runner starts the oldest short job first, but after 2 short jobs in
  a row while a long one waits, the oldest long one starts. `cli before` (rpg-planner) reorders inside a lane only.

## What the planner-path check reads

`classify.py` reads a kit's text and runs nothing. It judges the command behind `timeout`, `systemd-run`, `env`, `nice`,
`stdbuf` and `bwrap` (only known `bwrap` options followed by `--`; anything else is refused), and refuses a wrapper option it does not know (`env -S` included) and a command word that starts with `-`. rpg-planner's:
every `python -m src ...` (`serve` included), a script under `src/`, and the measure, SimQ, probe and spy commands in
`registries/host_queue.yaml`; `python -X ...` and `uv run python ...` are read through. A heavy step behind any other command
(`ionice`, `taskset`, `nohup`, `xargs`, `flock`, `time`, `coverage`, `systemd-run --unit x`, ...) is refused when a later word is
python, pytest or uv, or `-m` with an rpg-only module. **Not read, so the approving planner reads these by hand:** what
`bash other.sh`, `python -c`, `bash -c "..."` or a plain script runs; a script reached by `cd` or `env -C` into `src/`; a module
run by another module (`python -m cProfile ...`, `python -m coverage run ...`); and a simulation script run behind an unread
command without the word `python` (`nohup tools/evaluate_simq.py`).

## The worker check kit

`worker_check_kit.sh` (repository folder `tools/sessions/host_queue/`, installed beside the queue scripts) runs ruff,
mypy, pytest paths or one committed measurement script at an exact sha, for headless workers:
`host_ask.sh <installed kit> <sha> [RUFF_WANT=a:b] [MYPY_WANT=a:b] [TESTS_WANT=a:b] [MEM_WANT=3G] [MEASURE_WANT=script.py]`. It clones
the repository into the job's `work/` folder, runs each part in a 2G scope inside bubblewrap (read-only except `work/`),
keeps the logs in the job folder and ends with `VERDICT: ...`; rc 21 is a refusal with nothing run.
At the end it deletes the clone, the caches and pytest's temporary folders, also after a failed check; the logs and other files
in `work/tmp` stay.
The mypy part leaves out errors that are in the committed baseline, and a mypy code of 2 or more means nothing was checked. It reports
errors only in the files you name, not in files they import: name every file you changed. CI checks the rest.
The tests run in two processes, as in CI; a measurement runs in one. Measured on 2027-01-01: the same 8,984 tests took 12 minutes
instead of 21. The two share 2 GB. When they need more, the step is stopped and the verdict line says `OUT OF MEMORY`; that is no
finding about a test. `MEM_WANT=3G` gives the test step 3 GB. Ask with it for the largest checks only: about ten whole folders in one
job, such as all of `tests/unit/engine`, `combat`, `content` and `kernel` with `tests/architecture` (2.3 GB at its peak). Single
files, all scenes or all integration tests stayed between 0.4 and 1.2 GB.
A job asked with `MEASURE_WANT` or `MEM_WANT` counts as a measure job: only rpg-planner approves it.
The kit's memory limit is a variable, and it is read only when the installed kit equals the one in the repository. After a change to
the kit, planners' own approvals of its jobs are refused until the new copy is installed; rpg-planner can still approve them.

## What a job inherits

A job does not get the runner's environment or folder. It starts with an empty environment plus these names, each only if the
runner has it set: `HOME PATH LANG USER LOGNAME XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS UV_CACHE_DIR RPG_MEASURE_CACHE`; then
`HEAD_WANT` and the asked `*_WANT` values. A kit that needs another name sets it itself or asks rpg-planner to add it to the list
(`job_env_names` in `host_runner.sh`).

The kit starts in the folder named by the asked `TREE_WANT` value, else in its own run folder `host_runs/<id>`. `TREE_WANT` must
be an absolute path to an existing folder (and, like every value, only letters, digits and `._/:-`); if not, the row ends
`stopped` with a summary naming it and the kit never starts. `TREE_WANT` also reaches the kit like any `*_WANT` value.
`host_runs/<id>/job_env` records the start folder and the passed names, never values.

## Running, timeout, memory

The cap clock starts at launch, after the claim and every gate wait. The kit runs in its own session under
`systemd-run --user --scope -p MemoryMax=<cap>M -p OOMPolicy=continue`. The time cap is the runner's own deadline (it writes `host_runs/<id>/timeout` when it fires; only that marker makes `timed_out`, so a kit that exits 124 itself is `stopped`). A timeout or a cancel sends one SIGTERM to every process of the job's session (kits run work in the foreground, so bash defers its EXIT trap until the child ends; a second TERM would cut the trap short), waits `kill_grace_seconds`
(120), then SIGKILL (the runner checks the deadline every `HQ_POLL_SECONDS`, 2 s, so a cap can overrun by up to one poll), so a kit's EXIT trap can delete its scratch trees. The whole session is signalled, so a scope the kit opened
itself (`systemd-run --user --scope`) goes down with it. Limits: for a kit that nests its own scopes the outer MemoryMax does not
cap the real work and an inner OOM shows as the kit's own rc (`stopped`, not `oom_killed`); the time cap and cancel stay exact.

New terminal statuses: `cancelled`, `timed_out`, `oom_killed` (written by the runner), `expired` (stale ask). `host_wait.sh` ends on all of them (exit 1) and prints the end of the job's log on stderr, so the waiting seat or worker sees what failed.
A headless worker carries the time of its own end (`HEADLESS_DEADLINE`). `host_wait.sh` stops 12 minutes before it with exit 3 and says to commit and report
`waiting_host`, so the run ends with a report and not by a kill.

## Cancel

`python3 -m tools.sessions.host_queue.cli cancel <qNN> --reason "<text>"`. Allowed to the asking seat, the planner who approved the
job, and rpg-planner. A waiting job is withdrawn. A running job gets a flag file the runner polls (every 2 s); the row stays
`running` until the runner has ended the session, then says `cancelled by <who> at <time>: <reason>`. A job that has already ended
is refused. Every cancel request writes a `cancel-request` audit row; the `cancelled` status is written only when the runner ended a live job (a cancel that arrives after a clean finish leaves `ended`; one that arrives during the timeout grace leaves `timed_out`).

## Stale asks

An `asked` row older than `stale_ask_hours` (24) is marked `expired` the next time any job is approved through the CLI (`cli approve`; `host_approve.sh` does not run expiry), with an audit row that names
the seat; its seat can ask again. Approved and running rows never expire and always count as measure-active.

## Install and revert

Install at an empty queue with the runner idle, at a time agreed with rpg-planner: keep the `.pre-c3b` copy of the live files,
`cli install` (v6 is the default version), `cli verify` against the live lib, record the cut time. `host_queue_v6.env` is written
from the yaml and `verify` reports drift. To go back, at an empty queue: `cli revert-statuses` (v6 words become `stopped`), then copy
the `.pre-c3b` files back. The repo path is never in a script: set `HOST_QUEUE_REPO` for the runner and approve script; `host_ask.sh`
and `host_wait.sh` fall back to the repo they run from. Those two run only from an installed folder: `install` writes
`host_queue_installed` there, and a copy without it (the repo's `v6/`) stops, names the running queue and writes nothing.
`v5/` is the unedited rollback copy and has no such check: never run its scripts from the repo.
