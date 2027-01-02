---
ticket_id: TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering]
---

# Investigation: the viewer knows every tick of a recorded run

Checked on host ubuntu, 2027-01-02, Godot 4.8 stable.

- **Speed:** a nightly record (6.3 MB plain, 7200 ticks, with extra fields) opens in 0.4 s in GDScript: 38 ms to unpack, 365 ms to parse every line with `JSON.parse_string`. Kept whole it takes about 180 MB. No worker thread, no native code, no index file is needed.
- **Numbers:** Godot's JSON gives every number as a float (`[17.0, 17.0]`). Ids, ticks and tiles must be made whole once, in the reader, or texts read `human#18.0` and dictionary keys do not match.
- **Body ids** are text keys in `bodies` and numbers in `body` rows and marks: one form only, whole numbers, made in the reader.
- **Test add-on:** gdUnit4 6.2.3 (MIT) runs on Godot 4.8. A wrong test ends with rc 100, a good one with 0, in about 7 s with the start of the engine. Clicks do not exist in `--headless`, so tests run on a virtual screen.
- **Rules to follow:** `frontend/src/lib/reviewRecord/record.ts` and `timeline.ts`; the same lines come from `tools/rpg_measure/review_record_reader.py`. Shared results: five timelines in `tests/fixtures/review_record/timelines_expected.json`.
- **The web page's store** keeps one full map of bodies per tick. The viewer keeps the key and tick rows as they are and builds the picture of a tick from the key before it (at most 100 rows), so that a growing file needs no second way.
- **A known limit:** a record near the 200 MB cap would take several GB. Step 1 plays nightly runs; longer ones are refused with a clear message above a size set in one place.
