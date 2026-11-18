# Eval harness (staging-local, not under tools/: hard-wired to this case set and keep rule)
Order: `make_arms.py` -> `build_cases.py` -> `run.py prepare` -> `run.py run` -> `run.py judge` -> `run.py report`.
Trees go to /data/vboxuser/aw-eval-trees (13 x ~36 MB, outside the repo). Results under `results/`.
Committed before any run: rubric.md, cases.json, arm_A0.md, arm_A1.md, run.py. Status: NO RUN HAS HAPPENED.
Not yet verified: the exact `claude` flags in run.py (needs one smoke run, which waits for approval).
Defect-to-git table and dropped cases: see `case_table.md`.

## What this measures (read first)
Defect detection in a SNAPSHOT AUDIT of a tree and file scope, not the Architecture-Verify gate firing on a plan or diff. It is a
weaker proxy for the real use. Wide-scope audits tend to produce findings, so false positives are read relative to A0.
Only 3 positives are usable in the core block; the +2 margin is coarse. See addendum_PREREGISTRATION.md for the follow-up cases.
`results/smoke/` is a plumbing test (N714, arm A0), excluded from all counts.
