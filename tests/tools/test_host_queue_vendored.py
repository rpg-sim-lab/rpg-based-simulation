"""Vendored v5 files: byte identity, install, and no host path in the new code (TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT)."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from tests.tools.host_queue_support import CFG, REPO, make_root
from tools.sessions.host_queue import install

NEW_CODE = sorted((REPO / "tools/sessions/host_queue").glob("*.py")) + [REPO / "registries/host_queue.yaml"] + sorted((REPO / "tests/tools").glob("*host_queue*.py"))


def test_sha_table_covers_all_nine_and_matches_files() -> None:
    """Sha table covers all nine and matches files."""
    install.verify_vendored()
    assert set(install.read_table()) == set(install.REQUIRED)


def test_table_equals_the_live_copies() -> None:
    """Table equals the live copies."""
    live = os.environ.get(CFG.live_lib_env)
    if not live:
        pytest.skip(f"{CFG.live_lib_env} is not set; the live lib comparison runs on the host")
    assert install.verify_live(Path(live)) == []
    assert install.read_table()["busy_gate.sh"].startswith("b1b1bafc")


def test_vendored_copy_edit_is_refused(tmp_path: Path) -> None:
    """Vendored copy edit is refused."""
    copy = tmp_path / "v5"
    copy.mkdir()
    for f in (REPO / "tools/sessions/host_queue/v5").iterdir():
        (copy / f.name).write_bytes(f.read_bytes())
    (copy / "host_ask.sh").write_text("# edited\n", encoding="utf-8")
    with pytest.raises(install.InstallError, match="host_ask.sh differs"):
        install.verify_vendored(copy)


def test_header_drift_is_refused(tmp_path: Path) -> None:
    """Header drift is refused."""
    copy = tmp_path / "v5"
    copy.mkdir()
    for f in (REPO / "tools/sessions/host_queue/v5").iterdir():
        (copy / f.name).write_bytes(f.read_bytes())
    text = (copy / "host_queue_common.sh").read_text(encoding="utf-8").replace("\\tended'", "\\tended\\textra'")
    (copy / "host_queue_common.sh").write_text(text, encoding="utf-8")
    table = install.read_table(copy)
    table["host_queue_common.sh"] = install.actual_sha(copy / "host_queue_common.sh")
    (copy / "SHA256SUMS").write_text("".join(f"{s}  {n}\n" for n, s in table.items()), encoding="utf-8")
    with pytest.raises(install.InstallError, match="header"):
        install.verify_vendored(copy)


def test_install_copies_and_refuses_a_different_destination(tmp_path: Path) -> None:
    """Install copies and refuses a different destination."""
    root = make_root(tmp_path)
    assert (root / "host_runner.sh").read_bytes() == (REPO / "tools/sessions/host_queue/v5/host_runner.sh").read_bytes()
    (root / "host_wait.sh").write_text("# other\n", encoding="utf-8")
    with pytest.raises(install.InstallError, match="another content"):
        install.install(root)
    assert install.install(root, force=True)


def test_no_host_path_in_new_code() -> None:
    """No host path in new code."""
    offenders = [str(p.relative_to(REPO)) for p in NEW_CODE if re.search("/" + "mnt/", p.read_text(encoding="utf-8")) and p.name != "host_queue_support.py"]
    assert offenders == []
