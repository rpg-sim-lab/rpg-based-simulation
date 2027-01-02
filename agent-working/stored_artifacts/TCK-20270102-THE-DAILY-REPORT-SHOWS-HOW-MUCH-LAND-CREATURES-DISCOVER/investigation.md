---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER
artifact_type: investigation
date: 2027-01-02
tags: [testing]
---

# Investigation (planner, 2027-01-02)

- The review record of each batch run holds every change of position with the goal held then; its header holds terrain, buildings and nodes (`docs/observability/review_record.md`). The daily batch already reads it once per run in `nightly_batch_activity.Activity`. No observer, no event and no `src/` change is needed.
- Every tile of all 12 worlds has a terrain, and every catalogue terrain has a move cost, so all tiles can be walked on. A square counts when one of its tiles has a terrain in the header (index 0 or more).
- Measured on batch 53211483095 by a separate script of the planner: between 48 of 169 squares (`hero_guild_routing`, seed 42) and 240 of 299 (`frontier_marches`, seed 42) were visited, most of them on day 1. First entries under a curiosity goal: 23 and 24 in `highland_traverse`, few elsewhere; most first entries came while fleeing, looking for food or going to the guild.
- `kind` in the record is the species id. Each species in `data/content/living/species.yaml` names a `drive_profile`; the profiles are in `data/content/living/drive_profiles.yaml`. Today only the profiles `cautious_commoner` (humans) and `profit_seeker` hold a `curiosity` drive, so only humans explore.
- Model to copy: the long stands of #1531: `nightly_batch_stand.py`, `daily_report_stand.py`, the `stands` settings, `nightly_batch_record._new_sum`, the call in `daily_report_sections.glance_section`, and the two test files.
