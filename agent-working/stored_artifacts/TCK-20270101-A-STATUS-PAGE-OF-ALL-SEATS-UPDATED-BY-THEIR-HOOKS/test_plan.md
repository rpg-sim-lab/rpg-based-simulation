---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS
artifact_type: test_plan
tags: [ai, observability]
---

# Test plan: the status page

`tests/tools/test_seat_board.py` and `tests/tools/test_seat_board_post.py`; no test touches the network or the real state folder.

| Criterion | Test |
|---|---|
| 1 | a question, then each kind of record: only `human` closes it; PR open, merged, closed, unreadable (stays open, named as not read) |
| 2 | permission prompt, then `PostToolUse`: working again, the older ask still open |
| 3 | `agent_id`, a worker, an unknown session: no file written, no writer started |
| 4 | broken payload, missing transcript, full disk (write error): exit 0, no output |
| 5 | three changes, one write; same page twice, one write; a change while the writer works is not lost |
| 6 | public repository, source repository, no setting file, unreadable visibility: nothing sent; a fake secret in a closing text is left out |
| 7 | a working line carries its start time; a broken run or queue file gives a "could not be read" line |

Also run: every tests/tools file that names `seat_hook`, `stop_advisory`, `seat_status` or `daily_report`.
