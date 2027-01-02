# Viewer (Godot)

Shows recorded runs; the simulation decides everything. Plan: `docs/viewer/viewer_wiring_plan.md`.

- Engine: Godot **4.8 stable**, official build; check its SHA-512 against `SHA512-SUMS.txt` of that release before first use.
- Test add-on: gdUnit4 6.2.3 (`addons/gdUnit4`).
- Tests without a screen, from the repository root (seats): `tools/sessions/worker_godot.sh <worktree> test [res://test/<path>]`
- `core/` reads a review record and gives the world at any tick. It draws nothing and has no global state. What it promises: `docs/viewer/viewer_core.md`.
- Records are read from `.jsonl` or `.jsonl.gz`; above 60 MB plain they are refused (`RecordReader.MAX_PLAIN_BYTES`).
