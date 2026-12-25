"""Advisory branch overlap report (TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT), on a scratch repo; no `gh`."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING, STAGING_ARTIFACTS, TICKETS
from tools.sessions import branch_overlap as bo
from tools.sessions.prune_branches import PrData


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def _commit(tree: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (tree / rel).parent.mkdir(parents=True, exist_ok=True)
        (tree / rel).write_text(text, encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "change")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "t")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "t@example.invalid")
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q", "-b", "main")
    _commit(main, {"a.txt": "a\n", "b.txt": "b\n"})
    return main


def _branch(repo: Path, name: str, files: dict[str, str], start: str = "main") -> Path:
    tree = repo.parent / name
    _git(repo, "worktree", "add", "-q", "-b", name, str(tree), start)
    _commit(tree, files)
    return tree


def _plan(ticket: str, body: str) -> dict[str, str]:
    return {f"{STAGING_ARTIFACTS.as_posix()}/{ticket}/plan.md": body}


def _collect(repo: Path, prs: PrData | None = None) -> bo.Report:
    return bo.collect(repo, "main", prs)


def _paths(report: bo.Report) -> dict[tuple[str, str], list[tuple[str, bool]]]:
    return {(o.first, o.second): [(p.path, p.planned) for p in o.paths] for o in report.pairs}


def test_two_branches_changing_one_file_are_one_pair(repo: Path) -> None:
    _branch(repo, "one", {"a.txt": "1\n"})
    _branch(repo, "two", {"a.txt": "2\n"})
    assert _paths(_collect(repo)) == {("one", "two"): [("a.txt", False)]}


def test_different_files_are_no_pair(repo: Path) -> None:
    _branch(repo, "one", {"a.txt": "1\n"})
    _branch(repo, "two", {"b.txt": "2\n"})
    assert _collect(repo).pairs == ()


def test_ignored_files_make_no_pair(repo: Path) -> None:
    noisy = (f"{AGENT_MONITORING.as_posix()}/data/w/x.runs.jsonl", "docs/REGISTRY.yaml",
             (TICKETS / "working_log.csv").as_posix())
    for name in ("one", "two"):
        _branch(repo, name, {path: f"{name}\n" for path in noisy})
    assert _collect(repo).pairs == ()


def test_planned_path_and_folder_overlap_a_change(repo: Path) -> None:
    body = "# Plan\n\n## Files\n- `a.txt` `src/a.txt`\n- `pkg/` (new)\n\n## Other\n- `src/b.txt`\n"
    _branch(repo, "one", _plan("T1", body))
    _branch(repo, "two", {"src/a.txt": "2\n", "pkg/deep/m.py": "m\n", "src/b.txt": "2\n"})
    report = _collect(repo)
    assert _paths(report) == {("one", "two"): [("pkg/deep/m.py", True), ("src/a.txt", True)]}
    assert "  src/a.txt (planned)" in bo.render(report)
    assert (report.plans_read, report.plans_without_paths) == (1, 0)


def test_plan_without_a_files_section_is_counted(repo: Path) -> None:
    _branch(repo, "one", _plan("T1", "# Plan\n\n## Steps\n- `src/a.txt`\n"))
    report = _collect(repo)
    assert (report.plans_read, report.plans_without_paths, report.pairs) == (1, 1, ())


def test_a_moved_plan_is_read_only_where_it_now_is(repo: Path) -> None:
    _commit(repo, _plan("T1", "## Files\n- `src/a.txt`\n"))
    tree = _branch(repo, "one", {"c.txt": "c\n"})
    (tree / STAGING_ARTIFACTS / "T1" / "plan.md").unlink()
    _commit(tree, {"d.txt": "d\n"})
    assert _collect(repo).plans_read == 0


def test_a_squash_merged_branch_is_dropped_with_and_without_gh(repo: Path) -> None:
    done = _branch(repo, "done", {"a.txt": "1\n"})
    _commit(repo, {"a.txt": "1\n"})
    _branch(repo, "next", {"a.txt": "2\n"}, start="main~1")
    head = _git(done, "rev-parse", "HEAD")
    with_gh = _collect(repo, PrData({"done": (head,)}, frozenset()))
    assert (with_gh.finished, with_gh.compared, with_gh.pairs) == (1, ("next",), ())
    without = _collect(repo)
    assert without.pairs == () and "could not be filtered" in bo.render(without)


def test_a_stacked_branch_is_listed_as_stacked(repo: Path) -> None:
    _branch(repo, "low", {"a.txt": "1\n"})
    _branch(repo, "top", {"b.txt": "2\n"}, start="low")
    _branch(repo, "fresh", {"c.txt": "3\n"})
    _git(repo, "worktree", "add", "-q", "-b", "empty", str(repo.parent / "empty"), "main")
    report = _collect(repo)
    assert report.pairs == ()
    assert [(s.first, s.second, s.how) for s in report.stacked] == [("low", "top", "top contains low")]


def test_detached_is_counted_and_no_overlap_exits_zero(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _git(repo, "worktree", "add", "-q", "--detach", str(repo.parent / "loose"), "main")
    assert bo.main(["--root", str(repo), "--base", "main", "--no-gh"]) == 0
    out = capsys.readouterr().out
    assert "detached worktrees not compared: 1" in out and "no overlapping pair" in out


def test_json_holds_every_path_when_the_text_is_cut(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    files = {f"f{i:02}.txt": "x\n" for i in range(13)}
    _branch(repo, "one", files)
    _branch(repo, "two", {k: "y\n" for k in files})
    _branch(repo, "other", {"a.txt": "3\n"})
    args = ["--root", str(repo), "--base", "main", "--no-gh", "--branch", "one"]
    assert bo.main(args) == 0
    assert "... and 3 more" in capsys.readouterr().out
    assert bo.main([*args, "--json"]) == 0
    assert len(json.loads(capsys.readouterr().out)["pairs"][0]["paths"]) == 13


def test_pairs_are_ordered_by_count_then_name() -> None:
    def one(name: str, *paths: str) -> bo.BranchSet:
        return bo.BranchSet(name, frozenset(paths), frozenset())

    found = bo.find_overlaps([one("c", "x/1", "x/2"), one("b", "x/1"), one("a", "x/1", "x/2")])
    assert [(o.first, o.second) for o in found] == [("a", "c"), ("a", "b"), ("b", "c")]


def test_git_failure_exits_two(tmp_path: Path) -> None:
    assert bo.main(["--root", str(tmp_path), "--no-gh"]) == 2
