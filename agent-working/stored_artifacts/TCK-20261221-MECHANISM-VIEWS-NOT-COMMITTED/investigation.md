---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
artifact_type: investigation
tags: [process-improvement]
---

# Investigation (stage B)

Reader list of the 5 views: `agent-working/stored_artifacts/TCK-20261221-MECHANISM-VIEWS-BUILT-IN-CI/investigation.md` (stage A). Re-run on 21d40906f with `git grep`: no new reader, no markdown link to a view anywhere outside the generated HTML, and `website/` reads `registries/mechanisms.yaml`, not the views.

## Parallel run (retire contract step 4)
Condition met: five mechanism PRs after stage A (#1189). The main push run of mechanism-views.yml for each merge built 5 files, with no build-failed warning, byte-identical to the committed copies at that commit.

| PR | merge commit | run |
|---|---|---|
| #1192 | 40516c415 | 50812538057 |
| #1206 | d0cbc87de | 50986503316 |
| #1203 | a166462ad | 51031179787 |
| #1225 | af7c1cf46 | 51049816799 |
| #1232 | d4b3f3b4c | 51112733132 |

## Open PRs (2026-12-23)
None edits a view. #1200 (dependabot actions bump) edits test.yml.

## Positive control
An unparseable registry fails all 5 generators. A mechanism with no `id` fails 4; the system rollup view accepts it (`make mechanism-registry-validate` is the check for that, blocking in CI).
