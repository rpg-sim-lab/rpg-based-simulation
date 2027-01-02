# Viewer (Godot)

Shows recorded runs; the simulation decides everything. Plan: `docs/viewer/viewer_wiring_plan.md`.

- Engine: Godot **4.8 stable**, official build; check its SHA-512 against `SHA512-SUMS.txt` of that release before first use.
- Test add-on: gdUnit4 6.2.3 (`addons/gdUnit4`).
- Tests without a screen, from the repository root (seats): `tools/sessions/worker_godot.sh <worktree> test [res://test/<path>]`
- `core/` reads a review record and gives the world at any tick. It draws nothing and has no global state. What it promises: `docs/viewer/viewer_core.md`.
- The map and its parts: `docs/viewer/map.md`.
- The Windows build is made by `.github/workflows/viewer.yml` from `export_presets.cfg` (upload `viewer-windows`). For the watcher: `docs/viewer/viewer_on_windows.md`.

## See the map
From the repository root, with `godot` the 4.8 binary:

```
python3 viewer/tools/get_art.py
godot --headless --path viewer --import
godot --path viewer -- --record /full/path/to/review_record.jsonl.gz
```

The first line gets the pictures (without them everything is a stand-in), the second is needed once and after new scripts.

A record is also opened with O (the system's file window) or by dropping the file on the window. `--tick <n>` beside `--record` starts there, paused. `--check` beside `--record` opens, draws once, prints one line and ends with 0, or with 1 for a refused record or no pictures.

Save one tick as a picture (tick, zoom, middle tile x and y; after the path, if wanted, a window size such as `900x700` and a thing to open such as `creature:9` or `world`, which draw the HUD too):

```
godot --path viewer -s res://tools/save_picture.gd -- <record> 600 3 100 50 /full/path/to/map.png
```

Film a stretch of a record (words: record, tick, zoom, middle tile x and y, speed, seconds of film):

```
godot --path viewer --write-movie /full/path/film.avi --fixed-fps 20 -s res://tools/play_film.gd -- <words>
```

Mouse: drag with the left or middle button, wheel to zoom. Keys (`core/data/keys.json`): Space play or pause, Left and Right one tick, Minus and Equal slower and faster, Home and End first and last tick, PageUp and PageDown zoom, W A S D move, O open another record, Escape put away the sentence about a refused file, else close the opened thing, Backspace back to what was open before, H hide or show the HUD. The number alive at the top opens the world; the time bar below does what the time keys do.

- Records are read from `.jsonl` or `.jsonl.gz`; above 60 MB plain they are refused (`RecordReader.MAX_PLAIN_BYTES`).
