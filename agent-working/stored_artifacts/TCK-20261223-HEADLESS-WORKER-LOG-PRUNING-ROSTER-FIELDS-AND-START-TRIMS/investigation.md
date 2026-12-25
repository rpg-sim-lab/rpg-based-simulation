---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS
artifact_type: investigation
date: 2026-12-25
tags: [process-improvement, agent-monitoring]
---

# Investigation (planner, 2026-12-25)

- A run folder holds run.json, report.json, stream.jsonl, two log files, copies of settings and the start pack, and an empty `gh` folder. Seven runs take 3.1 MB in all, nearly all of it stream.jsonl. So pruning is not urgent; it is a limit for the time when workers run daily.
- Token counts read the session transcripts and run.json, not stream.jsonl, so pruning does not change them.
- The rule on refused calls and the plan lookup are both in the worker module; the lookup reads `staging_artifacts/` only.
- Case behind scope item 5: ticket 3 of the trial. The planner's ruling named a form that the settings refuse, the worker then used the form its rules name. The owner counted it as the ruling's mistake.
