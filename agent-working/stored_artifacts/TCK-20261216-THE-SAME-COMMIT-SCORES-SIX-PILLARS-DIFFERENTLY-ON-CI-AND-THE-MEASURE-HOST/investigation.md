---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261216-THE-SAME-COMMIT-SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST
date: 2026-12-25
tags: []
---

# Investigation: did CI and the measure host disagree

All executed or read from the job logs on 2026-12-25.

- The nightly job runs every anchored key at k0 under audit_mode and keeps its rows, so it served as the CI side. No new job was needed.
- At `3bafb548b` both keys matched it exactly under two hash seeds.
- At `c6952a0ca` the drift job's log holds the engine's own quality reports. They equal this host's runs; its pytest step failed on data status before any score comparison.
- The six differing numbers are in the log of the run at `b18564299` and not in the log of the run at `c6952a0ca`.
- A first suspicion, that `evaluate_simq` running all keys in one process changed results, was tested and did not hold for these two keys.
- Lesson: take a CI value from the engine report of the run at that commit, not from the newest failure message that printed one.
