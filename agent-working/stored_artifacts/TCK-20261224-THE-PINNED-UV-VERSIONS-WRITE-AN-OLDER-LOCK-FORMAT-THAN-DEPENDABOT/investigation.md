---
status: active
layer: testing
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-THE-PINNED-UV-VERSIONS-WRITE-AN-OLDER-LOCK-FORMAT-THAN-DEPENDABOT
phase: inprogress
date: 2026-12-24
tags: [testing]
---

# Investigation

- Lock revision uv writes (source `const REVISION`): 3 up to 0.12.19; 5 from 0.12.24 (not narrowed further) through 0.14.0.
- Dependabot runs uv 0.13.7 (dependabot-core `uv/helpers/requirements.txt`, read 2026-12-24), so it writes 5.
- 0.14.0 (2026-12-17, latest) is the first that refuses to lower a revision without `--refresh` (uv#23607).
- Releases 0.11.3 to 0.14.0: only 0.12.0, 0.13.0 and 0.14.0 have breaking-change sections (headings read; patch notes searched
  for lockfile and revision only). Against this repo's uv commands (`sync --locked`, `lock`, `lock --check --offline`, `export
  --frozen`, `pip install/freeze`, `run`, `venv`): no use of the removed flags (`--isolated`, `--virtual`, `--python-fetch`,
  `uv venv --system`, `native-tls`; one doc line names `--native-tls` as deprecated), no PEP 723 script, no `UV_LOCKED`/`UV_FROZEN`.
- 0.13.0 makes Python 3.15 uv's default: every `setup-uv` step passes `python-version`, the image sets `UV_PYTHON_DOWNLOADS=0`,
  and `.python-version` says 3.13. 0.14.0 changes the cache layout and writes `REQUESTED` only for direct requirements
  (installed metadata changes, which could change an environment digest).
- #1286 (head 6a9557dbb): `uv.lock` goes 3 -> 5, simplifies many markers, and bumps packages. CI is green on uv 0.11.2.
- Pins: 33 `version:` inputs in 8 workflows (test.yml 17, simq-nightly 4, nightly-batch 3, paired-arms 3, rpg-gate-report 2,
  rpg-stage 2 at 0.11.21, mechanism-views 1, slow-regression 1); `docker/backend.Dockerfile` (FROM tag + digest, header comment).
  The `setup-uv` action (v10.4.2) is the latest and needs no change. No test asserts the version number.
- Hosts: u24 has 0.11.21 at `~/.local/bin/uv`; ubuntu 0.11.2 (recorded 2026-10-09, not rechecked).
- Not shown: that 0.14.0 `sync --locked` accepts main's revision 3 lock, and that `uv lock` rewrites an already satisfied lock.
