---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS
artifact_type: plan
phase: open
date: 2026-12-20
tags: [testing]
---

# plan for TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS

## Approach
A `job` subcommand beside `run` in `cli.py`, and a new module `job.py` (pure: render, params hash, check). One tracked template `tools/test_architecture/behaviour_kit/templates/host_job.sh.tmpl` with `@@NAME@@` placeholders (not `$`, the script is full of shell variables). No `/mnt/` or `/home/` literal in the template: every host path is a param.

## Params (params.json, written next to kit.sh)
`base`, `head` (40-hex, the change under test), `stages` (list, each in KNOWN_STAGES), `roots` (list, may be empty; written into `tests.roots`), and the host paths: `repo` (the checkout the kit worktree is added to), `python`, `measure_dir` (the job folder; outputs go here), `host_gate` (busy_gate script). Paths come from flags or env (`BEHAVIOUR_KIT_REPO`, `..._PYTHON`, `..._MEASURE_DIR`, `BEHAVIOUR_KIT_HOST_GATE`); a missing one is a usage error. `--spies` is not added here (the cells-stage ticket adds it as one more param and one more template block).

## Template guards (each once; source: kit.v2.sh sha 952631d0)
HEAD_WANT required and checked against the detached worktree's HEAD; `git worktree add --detach` plus a trap removal; config built by `python -B` + yaml (load default.yaml, set `stages` and, when roots are given, `tests.roots`, dump) and then asserted by re-loading it through `config.load` (not grep, not sed); the qid snippet; the busy_gate sourced and checked before the kit; `/usr/bin/time -v -o time.out`; `python -B`; `kit_rc=` and `HOST JOB ENDED rc=` lines. First lines of kit.sh print `template sha256` and `params sha256` (comment plus echo).

## Check
`job --check <dir>`: read params.json, render, compare with kit.sh byte for byte, print a unified diff and exit 1 on any difference; exit 2 on a missing or invalid file. Also verifies the recorded template sha equals the template on disk (a stale kit after a template change fails).

## Order
1. job.py render/check + template. 2. CLI subcommand. 3. tests (golden kit.sh for a fixed params set, one-char edit fails, template has no host path, `bash -n` on the render, params validation, template-sha drift). 4. README section. 5. CI dispatch. 6. AC2 happens at kit 3's next host run (rendered kit; the job folder holds kit.sh, params.json).

## Out of scope
Lock passing, spies, any change to what a stage measures.
