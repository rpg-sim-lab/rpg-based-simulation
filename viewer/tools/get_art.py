"""Put the pictures of the pinned release, their names and the ground rules into `viewer/art/export/` (git ignores it).

Run from anywhere: `python viewer/tools/get_art.py`. The release is pinned in `viewer/art/release.json`.
The folder is put in place whole: a failed run leaves what was there before.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

VIEWER = Path(__file__).resolve().parents[1]
REPOSITORY = VIEWER.parent
RELEASE_FILE = VIEWER / "art" / "release.json"
EXPORT_DIR = VIEWER / "art" / "export"
RULES_FILE = REPOSITORY / "visual_assets" / "ground" / "ground_rules.json"

Exporter = Callable[[str, str, Path], None]


def run_export(catalog_id: str, release_id: str, out_dir: Path) -> None:
    """The asset store's own export, with names."""
    command = [sys.executable, "-m", "visual_assets.store", "export-runtime", "--catalog-id", catalog_id,
               "--release-id", release_id, "--names", "--out", str(out_dir)]
    subprocess.run(command, cwd=REPOSITORY, check=True)


def get_art(target: Path = EXPORT_DIR, release_file: Path = RELEASE_FILE, rules_file: Path = RULES_FILE,
            export: Exporter = run_export) -> Path:
    """Export into a new folder beside `target`, then put it in `target`'s place."""
    release = json.loads(release_file.read_text(encoding="utf-8"))
    target.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".export-", dir=target.parent))
    try:
        fresh = work / "new"
        export(release["catalog_id"], release["release_id"], fresh)
        shutil.copyfile(rules_file, fresh / "ground_rules.json")
        (fresh / ".gdignore").write_bytes(b"")  # the engine does not import these; they are read as bytes
        if target.exists():
            target.rename(work / "old")
        fresh.rename(target)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return target


if __name__ == "__main__":
    try:
        print(f"pictures are in {get_art()}")
    except (OSError, subprocess.CalledProcessError) as problem:
        sys.exit(f"the pictures were not fetched: {problem}")
