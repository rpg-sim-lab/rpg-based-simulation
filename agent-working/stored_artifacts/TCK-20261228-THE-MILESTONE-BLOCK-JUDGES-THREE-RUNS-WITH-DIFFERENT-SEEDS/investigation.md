---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-JUDGES-THREE-RUNS-WITH-DIFFERENT-SEEDS
artifact_type: investigation
date: 2026-12-28
tags: [testing, observability]
---

# Investigation

- `summary.json` of a batch holds `run_id`, `sha`, `seeds` and 24 cells, each with `world` and `seed`. Checked on three real runs started by hand with other seeds (52325847651, 52330575449, 52334804049; all on 7b9e9965e8): each has 24 cells, all with the numbers.
- Their pairs apart: 16 of 426, 14 of 462 and 18 of 489, so 3 to 4 in 100. These three are the "before".
- The present command takes run id and date by hand and does not look at commit or seeds, so a mix of commits would pass.
- The present target line counts scheduled daily runs. They use one pair of seeds and are skipped on unchanged code.
- `daily_report_growth` is used by `daily_report_sections`, `daily_report_text` and `daily_report_gather`; only `sections` reads the file.
