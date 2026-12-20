---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS
artifact_type: investigation
phase: open
date: 2026-12-20
tags: [testing]
---

# investigation for TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS

Written during planning. The source of the guards is `kit.v2.sh` (measurement disk, sha256 952631d0) from kit 3: K1 assert the stages line, K2 time -v, K3 qid. Both guards the lane-B kits repeat (HEAD_WANT, detached worktree, busy_gate, rc lines) are in the same file. `cli.py` has one `run` subparser; `config.parse` already rejects an unknown stage and bad `tests.roots`, so the template's assert reuses the loader rather than a grep. A `$`-placeholder template would collide with the shell's own variables; hence `@@NAME@@`. `tests.roots` exists only on kit 3's branch; the renderer writes it only when roots are given, and the kit's own config check fails loudly on an older tree.
