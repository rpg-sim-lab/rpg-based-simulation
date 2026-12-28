---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN
artifact_type: test_plan
phase: done
date: 2026-12-26
tags: [api-design]
---

# Test plan

| Criterion | Test |
|---|---|
| 1. joined bytes equal the closed file, no half line | `tests/api/test_review_record_route.py`, a reader following a pinned real kernel in 2 KiB pieces; the unit test for a half-written last line |
| 2. each refusal and edge | `tests/api/test_review_record_route.py` (status codes, texts) and `tests/unit/observability/test_review_record_reader.py` (links, pipe, `..`, long line, empty, end, past end, inside a line) |
| 3. state hash equal with and without a reader | the same real-kernel test, both arms with the record on |
| 4. security review | `security_review.md` beside this file |

The HTTP surface snapshot gets the one new route.

## Proof Plan
- level: unit for the reader; integration for the route over a real pinned kernel.
- proof kind: behaviour assertions on the bytes, status codes and state hashes.
- oracle source: the recorder's own closed file (`docs/observability/review_record.md`) and the run without a reader.
- expected effect: joined chunks equal the file; hashes equal; refusals answer as listed.
- selected commands: `pytest tests/unit/observability/test_review_record_reader.py tests/api/test_review_record_route.py tests/api/test_server_http_surface_characterization.py`
