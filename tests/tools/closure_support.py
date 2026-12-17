"""Shared helpers for the closure-layer tests (not a test module)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (REPO_ROOT, REPO_ROOT / "tools", REPO_ROOT / "tools" / "agent-monitoring"):
    sys.path.insert(0, str(_p))

import closure_record as cr  # noqa: E402
from tools.delivery.pr_status import CommandResult  # noqa: E402

HEAD = "a" * 40


def git(root, *args):
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=root, check=True,
                   capture_output=True)


def record(tid="TCK-A", refs=(), close_ts="2026-12-17T10:00:00Z", sessions=("s1",), schema=1):
    return {"schema": schema, "closure_id": f"{tid}#c1", "ticket_id": tid, "tier": "standard", "close_ts": close_ts,
            "base_sha": None, "session_ids": list(sessions), "seat_roles": {}, "run_ids": [], "gate_verdicts": [],
            "approval_refs_cited": list(refs), "supersedes": None, "writer": "hand"}


def put(root, rec, week="2026-W51", name=None):
    d = root / cr.CLOSURES_DIR / week
    d.mkdir(parents=True, exist_ok=True)
    (d / (name or f"{rec['ticket_id']}.c1.json")).write_text(json.dumps(rec, sort_keys=True), encoding="utf-8")


def commit_all(root, subject):
    git(root, "add", "-A")
    git(root, "commit", "-m", subject)


def fake_gh(pr_json=None, checks=None, comments=None, calls=None):
    """A run_command answering by command text; anything unlisted fails like an unavailable gh."""
    def run(cmd, timeout=30):
        text = " ".join(cmd)
        if calls is not None:
            calls.append(text)
        if "pr view" in text and pr_json is not None:
            return CommandResult(0, json.dumps(pr_json), "")
        if "check-runs" in text and checks is not None:
            page = int(text.rsplit("page=", 1)[1])
            return CommandResult(0, json.dumps({"check_runs": checks[(page - 1) * 100: page * 100]}), "")
        if "issues/comments/" in text and comments is not None:
            cid = int(text.rsplit("/", 1)[1])
            if cid in comments:
                return CommandResult(0, json.dumps(comments[cid]), "")
            return CommandResult(1, "", "HTTP 404 Not Found")
        return CommandResult(1, "", "gh unavailable")
    return run


PR = {"number": 12, "state": "MERGED", "mergedAt": "2026-12-17T12:00:00Z", "mergedBy": {"login": "owner"},
      "mergeCommit": {"oid": "m" * 40}, "headRefOid": HEAD, "reviews": [{"id": "R2"}, {"id": "R1"}], "latestReviews": []}
OK_CHECKS = [{"status": "completed", "conclusion": "success"}, {"status": "completed", "conclusion": "skipped"}]
