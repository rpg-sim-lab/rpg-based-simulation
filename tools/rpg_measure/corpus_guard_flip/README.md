# Corpus-guard flip kit (read-only measurement; nothing here runs until the u24 GO)

Measures 5 `@slow` guards of `tests/unit/worldassembly/test_corpus_diversity.py` on 4 arms: `git archive` of 0d1171961 (A), b18564299 twice (C1, C2: two separate fresh archive dirs), 8701f6b36 (B).
20 cells, strictly one at a time, in the order A, C1, B, C2 (the two same-commit arms are apart in time, so a host effect shows up in Q1).

- `launch.sh dry` / `--dry-run`: prints the planned commands and host checks; extracts nothing, runs no test, writes nothing. `launch.sh run <GO-ref>`: the real run.
- Envelope: setsid, its own `systemd-run --user --scope` (MemoryMax=3G, MemorySwapMax=0) per heavy step, `taskset -c 4-5`, refuses below MemAvailable 3 GB (at start, before the cells, and before every cell), TMPDIR / `--basetemp` / `MYPY_CACHE_DIR` under the out root on /data. A cell killed for memory, timed out, or never seen by the capture plugin is VOID, never FAIL.
- Versions: `versions.py` asserts the interpreter's pytest and mypy equal each archive's `uv.lock`; a mismatch stops the run before any cell.
- Capture without changing a test (method): `capture_plugin.py` is loaded with `-p`; before each test it wraps `_snap_failure` (the grade band and status check, per trial and pillar: live pillar, anchor, band) in the test's own module and `_within_score_tolerance` (the score check: actual, anchor, abs_floor, rel_pct) in `tests.simulation_quality.test_grade_regression`. The wrappers return the real result unchanged. Tolerance applied = max(abs_floor, rel_pct x |anchor|).
- The cell is CI's own command (`pytest <nodeid> --resource-budget large --tb=short -q`, one process per test, `PYTHONHASHSEED` unset as in CI) plus the plugin.
- The engine writes `data/runs` inside the archive. After every cell the driver MOVES it into the cell dir (nothing deleted) and checks the archive is exactly `git ls-tree -r <sha>` (`person_attack_tree_check.py`); a changed archive makes the cell VOID.
- Q2: `ci_extract.py` reads CI run 49472608145's `Slow regression` job log (read-only `gh`), splits it on the `[isolated]` lines, and extracts per test the verdict and every number it printed. `summary.py` compares it with the C1 and C2 arms.
- Seal: `SHA256SUMS` over the out dir plus a `STATUS` line, last. No edits after the seal.
