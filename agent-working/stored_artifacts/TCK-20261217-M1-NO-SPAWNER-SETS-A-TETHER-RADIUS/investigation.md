---
status: historical
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261217-M1-NO-SPAWNER-SETS-A-TETHER-RADIUS
date: 2026-12-17
tags: []
---

# Investigation: stage R1

The full inventory is the parent's: `agent-working/staging_artifacts/TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES/investigation.md` (rows R1-01 to R1-03).

Finding that shaped the stage (read and grep at 3699fa408, confirmed run-neutral by q87): `leash_radius > 0` was written only by the three `EntityGenerator` calls (and copied mother to newborn), all reached only behind OFF flags, certification code or tests. No compiled body had a tether, so building the spec's range as a bound would have switched one on for the first time. The owner picked option C (#1093 7799757328).
