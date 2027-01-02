"""TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD: store-only rows, their export into git and their readers."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING
from tools.sessions import context_size, seat_notes

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(_REPO_ROOT / "tools" / "agent-monitoring"))

import manifest  # noqa: E402
import monitoring_shard_paths as shards  # noqa: E402
import monitoring_store as store  # noqa: E402
import monitoring_store_export as export_cmd  # noqa: E402
import week_close  # noqa: E402
import week_close_nudge  # noqa: E402
import writer  # noqa: E402

WEEK = "2026-W52"
AFTER_WEEK = date(2027, 1, 5)


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=t", *args], cwd=cwd, check=True,
                   capture_output=True)


@pytest.fixture
def clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """A repository whose hook-written rows go to the store only."""
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.setattr(store, "MODE", "store")
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q")
    _git(main, "commit", "-q", "--allow-empty", "-m", "c")
    yield main


def _data(checkout: Path) -> Path:
    return checkout / AGENT_MONITORING / "data"


def _shard(checkout: Path, name: str = "b.tools.jsonl") -> Path:
    target = _data(checkout) / WEEK / name
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _only(checkout: Path, kind: str = "tools") -> Path:
    return checkout / ".git" / store.STORE_DIRNAME / store.ONLY_DIRNAME / WEEK / f"{kind}.jsonl"


def _row(n: int) -> str:
    return json.dumps({"ts": "2026-12-22T01:00:00Z", "n": n})


def _read(checkout: Path, kind: str = "tools") -> list[int]:
    return sorted(json.loads(line)["n"] for path in shards.read_paths(_data(checkout), kind)
                  for line in path.read_text().splitlines())


def _exports(checkout: Path) -> list[Path]:
    return sorted(_data(checkout).glob(f"*/*{store.EXPORT_MARK}*"))


def test_a_cloud_session_keeps_writing_git_shards(clone, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    target = _shard(clone)
    assert writer.write_line(target, _row(1))
    assert target.read_text() == _row(1) + "\n" and not _only(clone).exists()


@pytest.mark.parametrize("failure", ["mkdir", "lock", "append"])
def test_every_failed_store_write_falls_back_to_git(clone, monkeypatch, failure):
    if failure == "mkdir":
        (clone / ".git" / store.STORE_DIRNAME).write_text("a file where the store directory should be")
    elif failure == "lock":
        real = writer._acquire_lock

        def acquire(path: Path) -> None:
            if store.ONLY_DIRNAME in path.parts:
                raise TimeoutError("held")
            real(path)

        monkeypatch.setattr(writer, "_acquire_lock", acquire)
    else:
        _only(clone).mkdir(parents=True)  # a directory where the file should be
    target = _shard(clone)
    assert writer.write_line(target, _row(1))
    assert target.read_text() == _row(1) + "\n"
    assert not _only(clone).is_file()
    assert "store_write" in (target.parent / ".writer_health.jsonl").read_text()


def test_the_precompact_writer_reaches_the_store(clone):
    context_size.append_row("precompact", {"session_id": "s"}, str(clone))
    rows = list((clone / ".git" / store.STORE_DIRNAME / store.ONLY_DIRNAME).glob("*/precompact.jsonl"))
    assert len(rows) == 1 and not list(_data(clone).glob("*/*.precompact.jsonl"))


def test_the_check_after_a_compaction_reaches_the_store(clone: Path) -> None:
    """The second row goes to the host store and not to a git shard."""
    assert "missing" in seat_notes.compacted_note_line({"session_id": "s", "cwd": str(clone)}, clone, "seat", "none.md")
    (path,) = (clone / ".git" / store.STORE_DIRNAME / store.ONLY_DIRNAME).glob("*/precompact.jsonl")
    assert json.loads(path.read_text())["check"] == "after" and not list(_data(clone).glob("*/*.precompact.jsonl"))


def test_readers_see_store_rows_once_before_and_after_an_export(clone):
    for n in (1, 1):  # equal rows stay two rows
        writer.write_line(_shard(clone), _row(n))
    assert _read(clone) == [1, 1]
    export_cmd.export(clone)
    assert _read(clone) == [1, 1]
    writer.write_line(_shard(clone), _row(2))
    assert _read(clone) == [1, 1, 2]


def test_the_manifest_reads_store_rows_like_shard_rows(clone: Path) -> None:
    """Its line capture and its counts see the rows of a git shard and those kept only in the host store."""
    _shard(clone).write_text(_row(1) + "\n")
    writer.write_line(_shard(clone), _row(2))
    assert sorted(manifest.capture_lines(clone / AGENT_MONITORING)["tools.jsonl"]) == [_row(1) + "\n", _row(2) + "\n"]
    (tools,) = [r for r in manifest.build_manifest(clone / AGENT_MONITORING) if r["file"] == "tools.jsonl"]
    assert tools["line_count"] == 2


def test_a_second_export_adds_nothing_and_a_partial_line_is_left_out(clone):
    writer.write_line(_shard(clone), _row(1))
    with _only(clone).open("a") as handle:
        handle.write('{"n": 2')
    assert [rows for _, rows in export_cmd.export(clone)["written"]] == [1]
    assert export_cmd.export(clone)["written"] == []
    assert _exports(clone)[0].read_text() == _row(1) + "\n"


def test_an_export_that_is_not_a_prefix_is_refused_and_left_as_it_is(clone):
    writer.write_line(_shard(clone), _row(1))
    export_cmd.export(clone)
    target = _exports(clone)[0]
    target.write_text(_row(9) + "\n")
    assert export_cmd.export(clone)["refused"] == [target]
    assert target.read_text() == _row(9) + "\n"
    assert _read(clone) == [1, 9]


def test_a_second_clone_exports_its_own_file(clone, tmp_path):
    writer.write_line(_shard(clone), _row(1))
    export_cmd.export(clone)
    other = tmp_path / "other"
    other.mkdir()
    _git(other, "init", "-q")
    shutil.copytree(clone / AGENT_MONITORING, other / AGENT_MONITORING)
    writer.write_line(_shard(other), _row(2))
    export_cmd.export(other)
    assert len(_exports(other)) == 2 and _read(other) == [1, 2]


def test_a_data_root_outside_a_checkout_reads_no_store(clone, tmp_path):
    writer.write_line(_shard(clone), _row(1))
    plain = tmp_path / "data"
    (plain / WEEK).mkdir(parents=True)
    assert shards.read_paths(plain, "tools") == []


def test_the_close_counts_one_row_written_each_of_three_ways(clone, monkeypatch):
    target = _shard(clone)
    target.write_text(_row(1) + "\n")  # an older tree: git only
    monkeypatch.setattr(store, "MODE", "both")
    writer.write_line(target, _row(2))  # git and the mirror
    monkeypatch.setattr(store, "MODE", "store")
    writer.write_line(target, _row(3))  # the store only
    week_close.close_week(WEEK, _data(clone), AFTER_WEEK, main_checkout=None)
    assert _read(clone) == [1, 2, 3]
    assert (_data(clone) / WEEK / "tools.jsonl").read_text() == f"{_row(1)}\n{_row(2)}\n"
    assert _exports(clone)[0].read_text() == _row(3) + "\n"
    week_close.close_week(WEEK, _data(clone), AFTER_WEEK, main_checkout=None)
    assert _read(clone) == [1, 2, 3] and len(_exports(clone)) == 1


def test_a_week_only_the_store_holds_is_nudged_then_closed(clone):
    writer.write_line(_data(clone) / WEEK / "b.tools.jsonl", _row(1))
    assert not _data(clone).exists()  # no tree directory for the week
    assert _read(clone) == [1]
    assert week_close_nudge.weeks_needing_export(_data(clone), AFTER_WEEK) == [(WEEK, 1)]
    assert "1 row(s)" in week_close_nudge.close_nudge(_data(clone), AFTER_WEEK)
    week_close.close_week(WEEK, _data(clone), AFTER_WEEK, main_checkout=None)
    assert week_close_nudge.close_nudge(_data(clone), AFTER_WEEK) is None
    assert _read(clone) == [1]


def test_rows_written_to_the_store_reach_git_after_a_rollback(clone, monkeypatch):
    writer.write_line(_shard(clone), _row(1))
    monkeypatch.setattr(store, "MODE", "shards")
    writer.write_line(_shard(clone), _row(2))
    export_cmd.export(clone)
    in_git = [json.loads(line)["n"] for p in _data(clone).glob("*/*tools.jsonl") for line in p.read_text().splitlines()]
    assert sorted(in_git) == [1, 2] and _read(clone) == [1, 2]


def test_every_reader_path_sees_a_store_row(clone):
    import manual_actions  # noqa: PLC0415
    import manifest  # noqa: PLC0415
    import validate  # noqa: PLC0415
    from hand_closure_time import session_tool_rows  # noqa: PLC0415

    from tools.sessions import reset_boundary  # noqa: PLC0415

    writer.write_line(_shard(clone), json.dumps({"ts": "2026-12-22T01:00:00Z", "session_id": "s", "run_id": None}))
    writer.write_line(_shard(clone, "b.manual_actions.jsonl"),
                      json.dumps({"ts": "2026-12-22T01:00:00Z", "category": manual_actions.REFUSAL_CATEGORY}))
    writer.write_line(_shard(clone, "b.reset_boundary.jsonl"), json.dumps({"ts": "2026-12-22T01:00:00Z"}))
    shutil.rmtree(_data(clone))
    _data(clone).mkdir(parents=True)
    assert len(validate.load_data_glob(_data(clone), "tools")) == 1
    assert len(session_tool_rows("s", _data(clone))) == 1
    assert len(manual_actions.load_refusals(_data(clone))) == 1
    assert len(reset_boundary.read_rows(clone, _data(clone))) == 1
    assert manifest._scan_source(clone / AGENT_MONITORING, "tools.jsonl", "tools")["line_count"] == 1


def test_the_duckdb_views_see_a_store_row(clone):
    pytest.importorskip("duckdb")
    import duckdb_view  # noqa: PLC0415

    writer.write_line(_shard(clone), json.dumps({"ts": "2026-12-22T01:00:00Z", "tool": "Bash"}))
    con = duckdb_view.connect(_data(clone))
    assert con.execute("SELECT tool, week FROM tools").fetchall() == [("Bash", WEEK)]


def test_the_nudge_reads_neither_an_exported_week_nor_the_running_one(clone, monkeypatch):
    writer.write_line(_shard(clone), _row(1))
    export_cmd.export(clone)
    writer.write_line(_data(clone) / "2027-W01" / "b.tools.jsonl", _row(2))  # running on AFTER_WEEK
    read: list[Path] = []
    real = Path.read_bytes

    def spy(path: Path) -> bytes:
        read.append(path)
        data: bytes = real(path)
        return data

    monkeypatch.setattr(Path, "read_bytes", spy)
    assert week_close_nudge.weeks_needing_export(_data(clone), AFTER_WEEK) == []
    assert read == []


def test_the_close_exits_1_on_a_refused_export_after_doing_the_rest(clone, capsys):
    writer.write_line(_shard(clone), _row(1))
    export_cmd.export(clone)
    _exports(clone)[0].write_text(_row(9) + "\n")
    _shard(clone, "b.runs.jsonl").write_text(_row(5) + "\n")
    args = ["--week", WEEK, "--data-dir", str(_data(clone)), "--today", AFTER_WEEK.isoformat()]
    assert week_close.main(args) == 1
    assert "REFUSED" in capsys.readouterr().out
    assert (_data(clone) / WEEK / "runs.jsonl").read_text() == _row(5) + "\n"


def test_the_context_pilot_report_reads_store_only_precompact_rows(clone):
    import context_pilot_report  # noqa: PLC0415

    context_size.append_row("precompact", {"seat": "s"}, str(clone))
    assert [row["seat"] for row in context_pilot_report.monitoring_rows(clone, "precompact")] == ["s"]
