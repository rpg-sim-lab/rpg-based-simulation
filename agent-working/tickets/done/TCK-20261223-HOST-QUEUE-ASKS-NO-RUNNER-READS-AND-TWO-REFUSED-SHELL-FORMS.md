---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HOST-QUEUE-ASKS-NO-RUNNER-READS-AND-TWO-REFUSED-SHELL-FORMS
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-HOST-QUEUE-ASKS-NO-RUNNER-READS-AND-TWO-REFUSED-SHELL-FORMS

## Title
A host ask made with the repository's copy of host_ask.sh waits in a queue no runner reads, and the job check refuses two ordinary shell forms

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Both were met in daily use by agent-working-planner-u24, December 2026.
1. `host_ask.sh` keeps its queue beside itself. The repository's own copies (`tools/sessions/host_queue/v5/`, `v6/`) therefore write a `host_queue.tsv` in the worktree, print an id and exit 0, while the live runner reads only the installed folder.
2. The static check of a planner-approved job (`classify.py`) refuses a kit with `2>&1 <` or with `git -C $W`, so plain test kits go to rpg-planner for approval.
3. Added 2026-12-24 (found by testing-planner, reproduced by agent-working-planner-u24): the same check passes simulation steps as plain planner jobs, although `registries/host_queue.yaml` reserves them for rpg-planner. A safety gap; fixed in the same PR because it is the same parser.

## Scope
1. A client script run from a folder that is not an installed queue stops with a message naming the installed one, and writes nothing.
2. `classify.py` reads a redirection that follows `2>&1`, and applies the git allow list to the subcommand after `-C <dir>`, a variable included.
3. `classify.py` reads the options of the wrappers it strips, so the real command word is judged: `env` (`-i`, `-`, `-u NAME`, `--unset=`, `-C DIR`, `--`), `nice` (`-n N`, `-N`), `stdbuf` (`-oL` and the like). An option it does not know, `env -S` included, is a refusal. A command word that still starts with `-` is a refusal.
4. The repository's simulation entry point is rpg-planner's: every `python -m src ...`, `serve` included, and a script under `src/`. A Python option that takes a value (`-X dev`, `-W ignore`) and `uv run python ...` do not hide the module or script.

## Out of Scope
Installing the new version on the live queue (a planner step under the host rules); any wider approval: memory, time and rpg-only rules stay as they are.

## Acceptance Criteria
1. Running the repository's v6 copy of `host_ask.sh` exits non-zero, names the installed queue and creates no file.
2. The dry-run queues used by the tests still work.
3. A kit with `2>&1 < /dev/null` and one with `git -C "$W" rev-parse HEAD` pass the check.
4. `git -C "$W" push` and `git -C "$W" checkout` are still refused.
5. Each of these, with memory limit, timeout and gate in place, is rpg-only: `python -m src cli`, `python -m src sweep`, `python -m src serve`, `python src/__main__.py cli`, `env -i A=1 python -m src.simulation_quality.x`, `env -u V python tools/evaluate_simq.py`, `nice -n 10`, `stdbuf -oL`, `python -X dev` and `uv run python` before `tools/evaluate_simq.py`. One test per case.
6. `env -S "..."` and an unknown wrapper option are refused.
7. A plain test kit still passes with `env -i HOME=... PATH=... timeout 300 python -m pytest tests/tools/...`, with the timeout read after `env -i`; also when a test file it names has `simq` in its name.
8. Added 2026-12-24 (planner review of 7b662571f): a heavy step whose command word the check does not read is refused when a later word is python, pytest or uv by file name, or `-m` with an rpg-only module; `/usr/bin/timeout` and `/usr/bin/systemd-run` count as the plain names.

## Related Tickets
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT, TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD.

## Related Docs
docs/guides/delivery_process.md (Short path)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/host_queue/v6/, tools/sessions/host_queue/classify.py, tests/tools/

## Assumptions / Open Questions
Seen again 2026-12-23 (testing-planner): q339, a sound plain test kit, was refused for these two forms alone; q338 was refused for them and for real gaps. Workaround until fixed: `cd` first, separate output files.
- Refusals reproduced 2026-12-23 with `classify.analyze` at cf011922a. `2>&1 < /dev/null` is split at the `&`, giving a false step: "MemoryMax: step `1 < /dev/null` is not in a systemd --scope with MemoryMax". `git -C "$W" rev-parse HEAD` counts as heavy because the word after `git` is `-C`: "gate: step `git -C $W` has no rpg_host_gate before it". Item 1 was read in the code, not run.
- How a folder is known to be installed is the implementer's choice, for example a marker written by `install.py`.

- Item 3 reproduced 2026-12-24 with `classify.analyze` at b8a21db1a: all cases of criterion 5 gave planner_ok True with no reason. The live queue rows whose kit file still exists were re-read with the options stripped and the wider list: no job that the check passes runs a simulation (28 pass, the one new hit, q369, is pytest on a test file with simq in its name). Three passing rows (q219, q222, q223) have a kit file edited since, so this covers the files as they are now.
- `serve` is rpg-only because it runs the simulation; the tests that start it do so inside pytest, which the check does not see.
- Known limit, not in scope: the check does not read what `bash other.sh`, `python -c` or a plain script runs. The approving planner reads those by hand; the guide says so.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: the failures are in how a kit line or a client's folder is read, reproduced under Assumptions; no one source line shows them. An ask can look accepted and never run. Separately, harmless kits need a second planner's approval because of how a line is written, and a simulation step can pass as a plain job for the same reason.

## Approach
Refuse at the client, before an id is printed; widen the parser, not the rules; judge the real command word, and refuse what cannot be read.

## Revert Path
Revert the commit.

## Implementation Notes
- Item 1: `install` (v6) writes `host_queue_installed` into the queue root; `host_ask.sh` and `host_wait.sh` stop (rc 2) without it, before creating a file. The message names the folder of the running `host_runner.sh`, else `HOST_QUEUE_LIVE_LIB`. `cli verify` reports a live root without the marker.
- Accepted limits (planner, 2026-12-24): `v5/` stays byte-identical as the rollback copy, so its `host_ask.sh` still writes beside itself; the live queue gets the marker when the planner reinstalls (the installed scripts do not look for one).
- Item 2: `>&`, `<&` and `&>` no longer split a statement; the git allow list reads the subcommand after `-C <dir>`. A redirection in the command position is now always heavy.
- Item 3: wrapper options are parsed or refused; `python`/`uv` targets are read past options; `rpg_only.module_prefixes` holds `src`, and the new `rpg_only.script_dirs` holds `src`. `/usr/bin/env` and `/bin/env` count as `env`.
- Criterion 8: one general rule, no option list; it covers `systemd-run` with a separate option value.
- Not read, stated in docs/guides/host_queue.md: `bash other.sh`, `python -c`, `bash -c`, plain scripts, `cd`/`env -C` into `src/`, `python -m cProfile`/`coverage run` around a module, and a simulation script behind an unread command with no `python` word.

## Test Summary
rpg_light: host-queue files, test_session_headless_runs and test_seat_status 298 passed, 1 skipped; the other tests/tools files naming host_ask, classify or install 2401 passed, 40 skipped (run before criterion 8; none of them imports the host queue). Read-only replay of 302 kit files named in the live queue, old check against new: two verdicts changed, q339 and q379, both from refused to passing (the reported false refusals).

## Files Changed
tools/sessions/host_queue/{classify,cli,config,install}.py, v6/host_queue_common.sh, v6/SHA256SUMS; registries/host_queue.yaml; docs/guides/host_queue.md; tests/tools/test_host_queue_{classify,v6}.py.

## Completion Summary
A client script outside an installed queue now stops, two ordinary shell forms pass the job check, and simulation steps behind wrappers, Python options or `uv run` are rpg-planner's. Criteria 1 to 8 have tests. Not installed on the live queue.
