---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS
artifact_type: investigation
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# Investigation

Written while the change was built, after the draft existed.

- The draft's settings file differs from the asset worker's by one allowed command. Its deny list is the same.
- **Time limit.** `timeout` stood before each engine call with 540 s, so the import and the tests could take 18 minutes together. The worker's Bash call ends after 10, and it would then see no result.
- `timeout` without `-k` sends only the first signal. An engine that ignores it would run on.
- `timeout 0` means no limit, so a remainder of 0 or less must stop the run before `timeout` is called.
- **Import.** A healthy import prints no error line (tried by viewer-planner on Godot 4.8), so an error line there can fail the run. The import stays silent about a broken script that nothing loads; viewer ticket 1 covers that with a test that loads every script.
- `test_session_headless_runs` reads `limits.yaml` from HEAD, so it can only pass after the commit.
- The rule of rpg-private#2 8301971553 also stood in two guides; both are changed with the row.
