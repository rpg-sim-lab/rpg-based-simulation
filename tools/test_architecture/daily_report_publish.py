"""Build and post the daily world report from the host, on an issue of a private repository (TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE).

``python -m tools.test_architecture.daily_report_publish [--dry-run --out DIR] [--run-id ID]``, run in the checkout of the source repository.

It posts each finished daily batch of main that has no report yet, oldest first. The target is named only in ``target.json`` under
``<git common dir>/session-roles/daily-world-report/``; nothing is sent unless that repository is private and is not the source repository.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    TypeVar,
)

from tools.test_architecture import daily_report_gather as gather
from tools.test_architecture import daily_report_post as poster
from tools.test_architecture import nightly_batch_runs

WORKFLOW = "nightly-batch.yml"
MOST_PER_CALL = 5
_RUN_MARK = re.compile(r"<!-- run=([0-9]+) -->")
_REPO_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+$")
_UNREADABLE = (OSError, subprocess.CalledProcessError, ValueError, KeyError)
T = TypeVar("T")


class RefusedError(Exception):
    """Why nothing more is posted, in one line."""


def _run(*command: str) -> str:
    return subprocess.run(list(command), capture_output=True, text=True, check=True).stdout


class Host:
    """Everything the job asks GitHub and the checkout for; tests replace this object."""

    def login(self) -> str:
        """The login ``gh`` posts with."""
        return _run("gh", "api", "user", "--jq", ".login").strip()

    def source_repo(self) -> str:
        """The repository of this checkout."""
        return str(json.loads(_run("gh", "repo", "view", "--json", "nameWithOwner"))["nameWithOwner"])

    def visibility(self, repo: str) -> str:
        """``PUBLIC``, ``INTERNAL`` or ``PRIVATE``."""
        return str(json.loads(_run("gh", "repo", "view", repo, "--json", "visibility"))["visibility"])

    def comments(self, repo: str, issue: int) -> List[Dict[str, Any]]:
        """The issue's comments, oldest first."""
        return poster.Gh(repo, issue).comments()

    def runs(self, repo: str) -> List[Dict[str, Any]]:
        """The newest runs of the batch's workflow on main."""
        answer: Dict[str, List[Dict[str, Any]]] = json.loads(
            _run("gh", "api", f"repos/{repo}/actions/workflows/{WORKFLOW}/runs?branch=main&per_page=100"))
        return answer["workflow_runs"]

    def one_run(self, repo: str, run_id: int) -> Dict[str, Any]:
        """One run by its id."""
        run: Dict[str, Any] = json.loads(_run("gh", "api", f"repos/{repo}/actions/runs/{int(run_id)}"))
        return run

    def artifacts(self, repo: str, run_id: int) -> Dict[str, bool]:
        """Artifact name -> whether it has expired."""
        found = json.loads(_run("gh", "api", f"repos/{repo}/actions/runs/{int(run_id)}/artifacts?per_page=100"))["artifacts"]
        return {one["name"]: bool(one["expired"]) for one in found}

    def download(self, repo: str, run_id: int, which: str, name: str, out: Path) -> None:
        """``which`` is ``-n`` (one artifact by name) or ``-p`` (a pattern)."""
        _run("gh", "run", "download", str(int(run_id)), "-R", repo, which, name, "-D", str(out))

    def has_commit(self, sha: str) -> bool:
        """Whether the checkout holds the commit, which the merge list is read from."""
        return subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True).returncode == 0

    def text(self, repo: str, *batch: Any) -> str:
        """``batch`` is the summary, the records folder, the technical report and the earlier comments."""
        return gather.report_text(repo, *batch)

    def create(self, repo: str, issue: int, body: str) -> None:
        """Add one comment."""
        poster.Gh(repo, issue).create(body)

    def update(self, repo: str, issue: int, comment_id: int, body: str) -> None:
        """Change one comment."""
        poster.Gh(repo, issue).update(comment_id, body)


def _read(what: str, call: Callable[[], T]) -> T:
    try:
        return call()
    except _UNREADABLE as exc:
        raise RefusedError(f"{what} could not be read ({type(exc).__name__})") from exc


def state_dir() -> Path:
    """Where the host keeps the target file and the lock."""
    common = _read("the git directory", lambda: _run("git", "rev-parse", "--path-format=absolute", "--git-common-dir").strip())
    return Path(common) / "session-roles" / "daily-world-report"


def read_target(directory: Path, source: str, client: Any) -> Tuple[str, int]:
    """(repository, issue) that may be posted to, with a login whose comments are known as reports; raises ``RefusedError``."""
    found = _read("target.json", lambda: json.loads((directory / "target.json").read_text(encoding="utf-8")))
    repo, issue = (found.get("repo"), found.get("issue")) if isinstance(found, dict) else (None, None)
    if not (isinstance(repo, str) and _REPO_NAME.match(repo) and type(issue) is int and issue > 0):
        raise RefusedError("target.json does not name a repository and an issue")
    if repo.lower() == source.lower():
        raise RefusedError("the target is the source repository")
    if _read("the target's visibility", lambda: client.visibility(repo)) != "PRIVATE":
        raise RefusedError("the target repository is not private")
    if _read("the login", client.login) not in (poster.BOT, poster.OWNER):
        raise RefusedError("this login's comments are not known as reports, so a report would be posted again")
    return repo, issue


def _comments(client: Any, repo: str, issue: int) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = _read(f"the comments of issue {issue}", lambda: client.comments(repo, issue))
    return found


def pending(runs: Sequence[Mapping[str, Any]], comments: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    """The finished runs newer than the newest reported one, oldest first, up to the first that is still going."""
    marks = [int(run_id) for c in poster.reports(comments) for run_id in _RUN_MARK.findall(c["body"])]
    if not marks:
        raise RefusedError("no earlier report names its run, so what is still to report is not known")
    ready: List[Mapping[str, Any]] = []
    for run in sorted((one for one in runs if one["id"] > max(marks)), key=lambda one: one["id"]):
        if run["status"] != "completed":
            break
        ready.append(run)
    return ready


def _outage(kind: str, source: str, run: Mapping[str, Any]) -> str:
    return poster.outage_text(kind, run["id"], poster.report_day(run["created_at"], run["event"]), source)


def _download(client: Any, source: str, run_id: int, names: Mapping[str, bool], folder: Path) -> None:
    _read(f"the summary of run {run_id}",
          lambda: client.download(source, run_id, "-n", nightly_batch_runs.BATCH_ARTIFACT, folder / "batch"))
    (folder / "records").mkdir()
    prefix = gather.RECORDS_PATTERN.rstrip("*")
    if any(name.startswith(prefix) and not expired for name, expired in names.items()):
        _read(f"the records of run {run_id}", lambda: client.download(source, run_id, "-p", gather.RECORDS_PATTERN, folder / "records"))


def _built(client: Any, source: str, folder: Path, comments: Sequence[Mapping[str, Any]]) -> str:
    summary = json.loads((folder / "batch" / nightly_batch_runs.SUMMARY_FILE).read_text(encoding="utf-8"))
    if not client.has_commit(summary["sha"]):
        raise RefusedError("the batch's commit is not in this checkout; fetch origin main first")
    report = folder / "batch" / "report.md"
    technical = report.read_text(encoding="utf-8") if report.exists() else ""
    text: str = client.text(source, summary, folder / "records", technical, comments)
    return text


def text_of(client: Any, source: str, run: Mapping[str, Any], comments: Sequence[Mapping[str, Any]]) -> Optional[str]:
    """The text for one finished run; None for a run started by hand that was no batch."""
    names = _read(f"the artifacts of run {run['id']}", lambda: client.artifacts(source, run["id"]))
    if nightly_batch_runs.BATCH_ARTIFACT not in names:
        if run["event"] != "schedule":
            return None
        return _outage("skipped" if run["conclusion"] == "success" else "failed", source, run)
    if names[nightly_batch_runs.BATCH_ARTIFACT]:  # expired: it will never be readable, so it must not hold up the later runs
        return _outage("unwritten", source, run)
    with tempfile.TemporaryDirectory() as out:
        _download(client, source, run["id"], names, Path(out))
        try:
            return _built(client, source, Path(out), comments)
        except RefusedError:
            raise
        except Exception as exc:  # noqa: BLE001 - a report that cannot be written is said, never silent
            print(f"the report of run {run['id']} could not be written ({type(exc).__name__}: {exc})")
            return _outage("unwritten", source, run)


def _one(client: Any, source: str, run_id: int) -> List[Mapping[str, Any]]:
    run = _read(f"run {run_id}", lambda: client.one_run(source, run_id))
    if run["status"] != "completed" or run["head_branch"] != "main":
        raise RefusedError(f"run {run_id} is not a finished run of main")
    return [run]


def _chosen(client: Any, source: str, run_id: Optional[int], comments: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    if run_id is not None:
        return _one(client, source, run_id)
    return pending(_read("the runs of the batch", lambda: client.runs(source)), comments)


def _send(client: Any, target: Tuple[str, int], there: Sequence[Mapping[str, Any]], run_id: int, body: str) -> Dict[str, Any]:
    """Post or change the run's comment on the target; returns it as a comment for the runs after it."""
    repo, issue = target
    sent: List[str] = []

    def create(text: str) -> None:
        client.create(repo, issue, text)
        sent.append(text)

    def update(comment_id: int, text: str) -> None:
        client.update(repo, issue, comment_id, text)
        sent.append(text)

    done = poster.post(there, run_id, body, create, update)
    print(f"report of run {run_id}: {done}")
    return {"id": 0, "login": poster.OWNER, "body": sent[-1], "url": ""}


def publish(client: Any, source: str, target: Tuple[str, int], run_id: Optional[int]) -> None:
    """Post the report of each waiting run on the target."""
    earlier = _comments(client, source, gather.ISSUE)
    there = _comments(client, *target)
    posted = 0
    for run in _chosen(client, source, run_id, [*earlier, *there]):
        text = text_of(client, source, run, [*earlier, *there])
        if text is None:
            continue
        there.append(_send(client, target, there, run["id"], poster.full_references(text, source)))
        posted += 1
        if posted == MOST_PER_CALL:
            break
    if not posted:
        print("nothing to post")


def dry_run(client: Any, source: str, run_id: Optional[int], out: Path) -> None:
    """Writes what would be posted to ``out``, with the earlier reports and answers of issue #1355 only; posts nothing."""
    comments = _comments(client, source, gather.ISSUE)
    out.mkdir(parents=True, exist_ok=True)
    for run in _chosen(client, source, run_id, comments)[:MOST_PER_CALL]:
        text = text_of(client, source, run, comments)
        if text is None:
            print(f"run {run['id']}: no daily batch")
            continue
        body = poster.with_run_mark(poster.full_references(text, source), run["id"])
        (out / f"{run['id']}.md").write_text(body, encoding="utf-8")
        print(f"report of run {run['id']}: written, not posted")


def _locked_publish(client: Any, source: str, directory: Path, run_id: Optional[int]) -> None:
    target = read_target(directory, source, client)
    with open(directory / "lock", "a", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another job is posting; nothing done")
            return
        publish(client, source, target, run_id)


def main(argv: Optional[Sequence[str]] = None, client: Any = None, directory: Optional[Path] = None) -> int:
    """Exit 0 when done, 2 when stopped with a reason."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="write the text to --out and post nothing")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--run-id", type=int, help="this one run, with or without a report")
    args = parser.parse_args(argv)
    if args.dry_run != (args.out is not None):
        parser.error("--dry-run and --out go together")
    client = client or Host()
    try:
        source = _read("the source repository", client.source_repo)
        if args.dry_run:
            dry_run(client, source, args.run_id, args.out)
        else:
            _locked_publish(client, source, directory or state_dir(), args.run_id)
    except RefusedError as why:
        print(f"stopped: {why}")
        return 2
    except _UNREADABLE as exc:
        print(f"stopped: GitHub or a file could not be read or written ({type(exc).__name__})")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
