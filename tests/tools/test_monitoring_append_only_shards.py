"""TCK-20261222-SHARED-WEEKLY-MONITORING-FILES-CONFLICT-OPEN-PRS: manual_actions, reset_boundary, role_boundary,
governing_edits and context_over are written per branch, so two branches merge without the `union` driver (GitHub does not
apply it); readers and the week close see the bare weekly file and the shards as one. All writes go to scratch trees."""
import json
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING

pytestmark = pytest.mark.usefixtures("git_shard_rows")

_TOOLS = Path(__file__).resolve().parents[2] / "tools" / "agent-monitoring"
sys.path.insert(0, str(_TOOLS))

import generate_retro  # noqa: E402
import manual_actions as ma  # noqa: E402
import monitoring_batch_identifier as mbi  # noqa: E402
import session_layer_report as slr  # noqa: E402
import week_close as wc  # noqa: E402

from tools.sessions import boundary as bd  # noqa: E402
from tools.sessions import context_size as cs  # noqa: E402
from tools.sessions import reset_boundary as rb  # noqa: E402

KINDS = wc.APPEND_ONLY_KINDS
WEEK, AFTER = "2026-W42", date(2026, 10, 19)


def _week_now() -> str:
    return datetime.now(timezone.utc).strftime("%G-W%V")


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null",
                           *args], capture_output=True, text=True, check=False)


def _write_all_kinds(repo: Path, tag: str) -> None:
    data = repo / AGENT_MONITORING / "data"
    mbi._cache.clear()
    assert ma._write({"tag": tag}, data)
    record = {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": "HARD", "tag": tag}
    assert rb.append_row(record, repo)
    assert bd.write_event({"tag": tag}, data)
    assert bd.write_event({"tag": tag}, data, "governing_edits.jsonl")
    cs._append_row({"cwd": str(repo), "hook_event_name": "PostToolUse"}, f"s-{tag}", 2, 1, repo / "state")
    cs.append_row("precompact", {"session_id": f"s-{tag}"}, str(repo))


def _merge_both(repo: Path, monkeypatch) -> list[str]:
    """Branches `a` and `b` each write all kinds from main; merge a then b. Returns the files left conflicted."""
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    monkeypatch.chdir(repo)
    week_dir = repo / AGENT_MONITORING / "data" / _week_now()
    week_dir.mkdir(parents=True)
    (repo / ".gitignore").write_text(".claude/\n*.lock\nstate/\n")
    for kind in KINDS:
        (week_dir / f"{kind}.jsonl").write_text('{"tag":"seed"}\n')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "seed")
    for branch in ("a", "b"):
        _git(repo, "checkout", "-qb", branch, "main")
        _write_all_kinds(repo, branch)
        _git(repo, "add", "-A")
        assert _git(repo, "commit", "-qm", branch).returncode == 0
    _git(repo, "checkout", "-q", "main")
    assert _git(repo, "merge", "-q", "--no-edit", "a").returncode == 0
    _git(repo, "merge", "--no-edit", "b")
    return _git(repo, "diff", "--name-only", "--diff-filter=U").stdout.split()


def test_two_branches_writing_every_kind_merges_without_the_union_driver(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    assert _merge_both(repo, monkeypatch) == []
    names = {p.name for p in (repo / AGENT_MONITORING / "data" / _week_now()).glob("*.jsonl")}
    assert {f"{branch}.{kind}.jsonl" for branch in ("a", "b") for kind in KINDS} <= names


def test_the_same_writes_to_the_bare_files_conflict(tmp_path, monkeypatch):
    def bare(kind, iso_week=None, cwd=None):
        return Path(cwd or ".") / AGENT_MONITORING / "data" / iso_week / f"{kind}.jsonl"

    monkeypatch.setattr(mbi, "resolve_write_target", bare)
    conflicted = _merge_both(tmp_path / "repo", monkeypatch)
    assert sorted(Path(p).name for p in conflicted) == sorted(f"{kind}.jsonl" for kind in KINDS)


def _rows(kind: str) -> list[dict]:
    extra = {"manual_actions": {"category": ma.REFUSAL_CATEGORY, "seat": "s", "type": "t"}, "reset_boundary": {"kind": "HARD"},
             "role_boundary": {"kind": "edit"}, "governing_edits": {"path": "CLAUDE.md", "basis": "path"}, "context_over": {}, "precompact": {}}[kind]
    return [{"ts": f"2026-10-1{n}T00:00:00Z", "refused_at": f"r{n}", **extra} for n in (3, 4, 5)]


def _jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows), encoding="utf-8")


def _read_back(data: Path, monkeypatch) -> tuple:
    monkeypatch.setattr(generate_retro, "DEFAULT_TOOLS_FILE", data)
    monkeypatch.setattr(slr, "merged_governing_commits", lambda week, cutoff: {})
    return (generate_retro._session_layer_section([], WEEK, None, []), generate_retro._reset_declarations(WEEK),
            ma.load_refusals(data), rb.read_rows(data, data))


def test_a_week_split_over_the_bare_file_and_shards_reads_like_one_bare_file(tmp_path, monkeypatch):
    one, split = tmp_path / "one", tmp_path / "split"
    for kind in KINDS:
        first, second, third = _rows(kind)
        _jsonl(one / WEEK / f"{kind}.jsonl", [first, second, third])
        _jsonl(split / WEEK / f"{kind}.jsonl", [first])
        _jsonl(split / WEEK / f"z.{kind}.jsonl", [second])
        _jsonl(split / WEEK / f"a.{kind}.jsonl", [third])
    expected = _read_back(one, monkeypatch)
    assert expected[0] and expected[1]["HARD"] == 3 and len(expected[2]) == 3 and len(expected[3]) == 3
    assert _read_back(split, monkeypatch) == expected


@pytest.mark.parametrize("kind", KINDS)
def test_week_close_folds_the_shards_keeps_every_row_and_a_second_run_changes_nothing(tmp_path, kind):
    data = tmp_path / "data"
    first, second, third = _rows(kind)
    _jsonl(data / WEEK / f"{kind}.jsonl", [first])
    _jsonl(data / WEEK / f"b1.{kind}.jsonl", [third])
    _jsonl(data / WEEK / f"b2.{kind}.jsonl", [second])
    wc.close_week(WEEK, data, AFTER, main_checkout=None)
    after = (data / WEEK / f"{kind}.jsonl").read_bytes()
    assert [json.loads(x) for x in after.decode().splitlines()] == [first, second, third]
    assert [p.name for p in (data / WEEK).glob(f"*{kind}.jsonl")] == [f"{kind}.jsonl"]
    wc.close_week(WEEK, data, AFTER, main_checkout=None)
    assert (data / WEEK / f"{kind}.jsonl").read_bytes() == after


@pytest.mark.parametrize("kind", KINDS)
def test_main_checkout_rows_are_swept_from_either_file_name(tmp_path, kind):
    data, main_data = tmp_path / "wt" / "data", tmp_path / "main" / AGENT_MONITORING / "data"
    first, second, _third = _rows(kind)
    (data / WEEK).mkdir(parents=True)
    _jsonl(main_data / WEEK / f"{kind}.jsonl", [first])
    _jsonl(main_data / WEEK / f"main.{kind}.jsonl", [second])
    result = wc.close_week(WEEK, data, AFTER, main_checkout=tmp_path / "main")["main_checkout_append_only"][kind]
    assert result["swept"] == 2
    assert [json.loads(x) for x in (data / WEEK / f"{kind}.jsonl").read_text().splitlines()] == [first, second]


def test_one_main_checkout_source_that_fails_or_skips_is_reported_and_the_other_is_still_swept(tmp_path, monkeypatch):
    data, main_data = tmp_path / "wt" / "data", tmp_path / "main" / AGENT_MONITORING / "data"
    first, second, _third = _rows("context_over")
    (data / WEEK).mkdir(parents=True)
    _jsonl(main_data / WEEK / "context_over.jsonl", [first])
    _jsonl(main_data / WEEK / "main.context_over.jsonl", [second])
    real = wc._sweep_file

    def broken_bare(src, canonical):
        if src.name == "context_over.jsonl":
            raise OSError("unreadable")
        return {**real(src, canonical), "skipped": "partly read"}

    monkeypatch.setattr(wc, "_sweep_file", broken_bare)
    result = wc.sweep_main_checkout_append_only(WEEK, data / WEEK, tmp_path / "main")["context_over"]
    assert result["swept"] == 1
    assert "sweep of context_over.jsonl failed: OSError: unreadable" in result["skipped"]
    assert "main.context_over.jsonl: partly read" in result["skipped"]


def test_a_writer_whose_target_cannot_be_written_returns_false_and_raises_nothing(tmp_path):
    blocked = tmp_path / "blocked"
    blocked.write_text("a file, not a directory")
    mbi._cache.clear()
    assert ma._write({"x": 1}, blocked) is False
    assert bd.write_event({"x": 1}, blocked) is False
    assert rb.append_row({"ts": "2026-10-12T00:00:00Z"}, tmp_path, blocked) is False
