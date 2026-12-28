---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING
date: 2026-12-28
---

# Test plan

| Criterion | Test |
|---|---|
| 1 | transcripts, run records and a small git repository made in `tmp_path`; day edge 16:59:59Z / 17:00:00Z; one message id on two rows counted once; a model without a price named; helper, worker and seat cost in their groups |
| 1 | non-blocking FAIL rows and ids without a ticket are not failures; FAIL then PASS is not "closed with a failed check" |
| 2 | section headings in order; each part raising in turn gives "not available" and the rest; empty day; ubuntu named as missing |
| 2 | each warning appears just over its limit and not at it |
| 3 | marker string in user, assistant, tool and summary text of the test transcript: absent from day file, report and prompt |
| 4 | no `target.json`, public repo, equal repos, `gh` failing: no post call made |
| 5 | marker present in the comments: no post call, rc 0; on page two too |
| 6 | non-zero rc, timeout, bad JSON, too long, link, `@`, number not in the input: posted without text |
| timer | templates: no CPUQuota, caps, command and flags exist |

Commands: the light test script with the new files and `tests/tools/test_agent_working_paths_guard.py`; ruff; mypy on the new files (queued check).
Planner: run 2026-12-27 and 26 on the real data with `--print` and compare with the approved sample the planner holds; no figures in the ticket.
