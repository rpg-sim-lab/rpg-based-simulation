---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS
phase: done
date: 2026-12-20
tags: [testing]
---

# TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS

## Title
The behaviour kit renders each host job script from one reviewed template and its params

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Speed lever (lead, owner #1093 7884003786). Kit 3's AC4 script needed a v2 for three guards (the stages assert, /usr/bin/time, qid), and lane B's kits re-review the same wrapper lines on every version. One template, rendered with params, makes a kit review "template sha + params".

## Scope
1. `python3 -m tools.test_architecture.behaviour_kit job --base <sha> --head <sha> --stages <list> [--spies ...] [--roots ...] --out-dir <dir>` writes `<dir>/kit.sh` and `<dir>/params.json` from `tools/test_architecture/behaviour_kit/templates/host_job.sh.tmpl`. The template carries every guard once:
   - HEAD_WANT check and a detached worktree with a trap cleanup;
   - a stages config built by yaml (not sed) and asserted;
   - the qid snippet;
   - busy_gate before the kit;
   - `/usr/bin/time -v`;
   - `python -B`;
   - the rc lines and "HOST JOB ENDED".
2. Host paths come from params or env, never from the template (it is tracked). The rendered kit.sh's first lines print the template sha256 and the params sha256.
3. `behaviour_kit job --check <dir>` re-renders and diffs against the kit.sh on disk; any hand edit is a non-empty diff and exit 1.
4. README: kit review = check the template sha matches main, read params.json, run `--check`.

## Out of Scope
Lock-passing between stages (after seat-comms C3); spy plugins (TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-...).

## Acceptance Criteria
- AC1 (CI): render tests (golden kit.sh for a fixed params set), `--check` passes on a clean render and fails on a one-character edit, no `/mnt/` literal in the template, and a rendered script passes `bash -n`.
- AC2 (post-merge, first use): the next host kit is rendered, and its job folder holds kit.sh, params.json and the template sha. CI stand-in: a test renders kit 3's q131 parameters and checks every guard line of kit.v2.sh.
- AC3: mypy and code health are clean.

## Related Tickets
TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE (its kit.v2 guards are the template's source).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
behaviour-kit-tests-ac4/kit.v2.sh (measurement disk), sha256 952631d0.

## Related Code Areas
tools/test_architecture/behaviour_kit/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Hand-written host job scripts repeat the same guards and need a review loop each time (the guards now live once in tools/test_architecture/behaviour_kit/templates/host_job.sh.tmpl:1).

## Approach
One tracked template and a renderer; review checks the template sha and the params.

## Revert Path
Revert the PR; hand-written kit scripts still work.

## Implementation Notes
New `job.py` (render, write, check) and `templates/host_job.sh.tmpl` with `@@NAME@@` placeholders; `cli.py` gains the `job` subcommand. Planner notes J1-J4 applied: `kit_head` param and HEAD_WANT equality (rc 76), every value `shlex.quote`d and unknown/missing/leftover refused, stages asserted in order after `config.load`, `--check` names the template path and tree HEAD. No `--spies` (cells ticket). README is templates/README.md.
## Test Summary
tests/tools/test_behaviour_kit_job.py: golden render, no host path in the template, `bash -n` incl. a path with a space and a quote, `--check` clean / one-character edit / edited params / template drift / missing files, param refusals, leftover placeholder, the CLI end to end, and the q131 guard-line stand-in. CI by dispatch (run 50607544606: all green but the manual-dispatch-only calibration step, cancelled; planner owns it). No local pytest, no host run.
## Files Changed
tools/test_architecture/behaviour_kit/{job.py,cli.py,templates/host_job.sh.tmpl,templates/README.md}; tests/tools/test_behaviour_kit_job.py; tests/tools/fixtures/behaviour_kit/job/kit.golden.sh; this ticket and its staging artifacts.
## Completion Summary
AC1 and AC3 met in CI. AC2 is post-merge (first use: the next host kit is rendered and its job folder holds kit.sh, params.json and the template sha); the q131 stand-in test covers every kit.v2.sh guard line meanwhile. Known gap: the `Perf / cert / arena` calibration step cancelled on dispatch; unrelated to this change, owned by testing-planner.
