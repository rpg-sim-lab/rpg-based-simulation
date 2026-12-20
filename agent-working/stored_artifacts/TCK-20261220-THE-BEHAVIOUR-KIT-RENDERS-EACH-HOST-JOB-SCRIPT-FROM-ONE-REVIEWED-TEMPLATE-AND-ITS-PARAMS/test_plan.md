---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS
artifact_type: test_plan
phase: open
date: 2026-12-20
tags: [testing]
---

# test_plan for TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS

## Proof Plan

- Level: unit tests on GitHub CI (no host slot, no local pytest); AC2 is kit 3's next host run.
- Proof kind: golden file for a fixed params set; negative cases (one-character edit, params edit, template drift, bad params); `bash -n` on a render; a scan of the template for host paths.
- Oracle source: kit.v2.sh sha 952631d0 for the guard list; the ticket's AC1 list.
- Expected effect: the render of fixed params equals the checked-in golden; `--check` exits 0 on it and 1 on any one-character edit with a diff; the template holds no `/mnt/` or `/home/`; a render passes `bash -n`; a missing path param is a usage error.
- Selected commands: `gh workflow run test.yml --ref testing-kit-job-template` (Tools a-e / f-z run tests/tools).
