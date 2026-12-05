---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
artifact_type: test_plan
tags: [simulation-quality, regression, determinism]
---

# Test plan: Scope B kit

No product behaviour changes. What has to be shown is that the kit measures what it claims.

1. Offline unit test (fast, no engine): the summary over hand-made arm JSONs gives the right gate lines: deterministic vs FLAKY (a pillar value or digest differs); window PASS vs WINDOW-WRONG; first bad commit = 346c2dc78 or c505357b3 by the 346c2dc78 verdict. The spy's digest drops `event_id` and `run_id` only (a hand-made pair of logs differing only in those gives one digest; differing in a payload gives two). Its normaliser check matches `QualityReportBuilder.build` on hand-made values. The wraps record exactly one report per call.
2. Kit preflight (`kit_preflight.py`, its own S9): checks a-i on two trees; the fixture is a real GF123 run, which must pass the spy's positive control.
3. In the real runs: the spy's positive control per pillar (normalized == raw/D, one report per trial, the tree unchanged); a VOID is reported, not patched.
4. Static: ruff on the new files, the file-name test, `make code-health` verdict line.
