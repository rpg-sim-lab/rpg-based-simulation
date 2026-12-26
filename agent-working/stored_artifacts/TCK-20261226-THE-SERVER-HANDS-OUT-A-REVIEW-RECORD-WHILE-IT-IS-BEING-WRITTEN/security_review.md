---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN
artifact_type: report
phase: done
date: 2026-12-26
tags: [api-design]
---

# Security review (security-reviewer, on commit f84d795e1)

**Verdict: APPROVED.** No traversal, link-following, header-injection, authentication or bounds hole found. The probe was a minimal FastAPI app with this router and `GZipMiddleware`; "read" marks what was checked by reading only.

## Findings, and what was done
1. **Low, resource use.** A line near 16 MiB is sent alone whatever `max_bytes` says: reader peak 32 MB per request, 54 MB and 0.8 s CPU with gzip. One key may burst 30 calls (measured), so about 1.5 GB in parallel is possible (extrapolated, not measured). A half-written long line is re-read on every poll. It needs a record with very large header or key rows; the real record looked at had a longest line of 2.2 KB. **Kept:** 16 MiB is the accepted plan's limit.
2. **Low, error mapping** (read). Any non-permission `OSError` was answered as "missing", so descriptor exhaustion or a disk error told a follower the run was gone. **Fixed after the review:** only `ENOENT`, `ENOTDIR` and `ENAMETOOLONG` are absence; a socket (`ENXIO`) is "not a plain file"; the rest is a server error. Unit test added.
3. **Info, older code.** `sanitize_id` accepts a trailing newline; it stays one path component and is not echoed. Not changed here.
4. **Info** (read). Any API key can read any run's record, seed and world state included; there is no per-client ownership, as on the other run routes.

## Checked and found sound
Path forms (`..`, NUL, non-ASCII digits, 5000 characters); linked folder, linked record, pipe, directory, socket; no check/use gap (read); no descriptor growth over 450 requests; offset and `max_bytes` bounds; a footer reason with CR/LF goes out as `unknown`; refusal texts name no path; a deeply nested or non-UTF-8 last line causes no 500; no key gives 401; the admission limit throttles after 30 calls. Cross-origin browsers cannot read the `X-` headers (no `expose_headers`), which is not a security matter.
