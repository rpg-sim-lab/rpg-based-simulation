#!/usr/bin/env python3
"""tools/agent-monitoring/closure_view.py: L2, the derived closure view (TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS).

Joins the L1 closure records with the working log, git history and GitHub into one row per closure:
ticket -> sessions -> PR -> CI -> decision. Read-only: it writes only to stdout or `--out`, never to a tracked path by
default, and never stores anything (L2 has no storage of its own; it is regenerated, never hand-edited).

Inputs: L1 files (working tree, or `--ref` blobs read with git so the retro can read origin/main); the working log
(only for `--unrecorded-since`); the PR number from the squash commit that added the L1 file on the main ref (its
subject ends `(#N)`, so no API call); and `gh`, read-only, through an injected `run_command` (the pr_status pattern):
`gh pr view`, the head's check runs, and each cited approval comment. No token appears in any output.

Rules:
- Deterministic: rows sorted by closure id, keys sorted, no wall-clock field. Same inputs, same bytes. `--gh-fixture DIR`
  replaces `gh` with files named after the sanitised command, so a run is byte-identical offline.
- A fact that cannot be read is null plus an entry on `missing` naming why (`no_l1`, `no_pr`, `gh_unavailable`,
  `no_fixture`, `approval_unresolved`, `duplicate_record`); never a guess, never an empty result read as success.
- Approvals are CITED in L1, not verified. Each cited ref is resolved here, read-only, through
  `gh api repos/{owner}/{repo}/issues/comments/<id>`: it must exist and its `issue_url` must name the cited issue. A ref
  that does not resolve is `approval_unresolved`, and only a resolved ref counts toward the `decision` link.
- More than one `closures/*/<ticket>.c*.json` for a closure is `duplicate_record`, with every path named.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_REPO_ROOT_STR = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT_STR not in sys.path:
    sys.path.append(_REPO_ROOT_STR)
import closure_record  # noqa: E402
from tools.agent_working_paths import TICKETS  # noqa: E402
from tools.delivery import pr_status  # noqa: E402

NO_FIXTURE = "no fixture"
_PR_SUBJECT_RE = re.compile(r"\(#(\d+)\)\s*$")
_CI_OK = frozenset({"success", "neutral", "skipped"})
_KEY_RE = re.compile(r"[^A-Za-z0-9]+")


def fixture_key(cmd: list) -> str:
    """The fixture file stem for a command: its words joined, every run of non-alphanumerics becoming `_`."""
    return _KEY_RE.sub("_", " ".join(str(c) for c in cmd)).strip("_")


def fixture_runner(directory: Path):
    """A `run_command` that answers from `<dir>/<key>.json` (stdout, exit 0) or `<key>.fail` (exit 1); no file is
    `NO_FIXTURE`. Never touches the network."""
    directory = Path(directory)

    def run(cmd: list, timeout: int = 30) -> pr_status.CommandResult:
        key = fixture_key(cmd)
        ok, bad = directory / f"{key}.json", directory / f"{key}.fail"
        if ok.is_file():
            return pr_status.CommandResult(0, ok.read_text(encoding="utf-8"), "")
        if bad.is_file():
            return pr_status.CommandResult(1, "", "fixture marks this command as failing")
        return pr_status.CommandResult(1, "", f"{NO_FIXTURE}: {key}")

    return run


def _reason(error: "str | None") -> str:
    return "no_fixture" if error and NO_FIXTURE in error else "gh_unavailable"


def _git(root: Path, args: list) -> "tuple[str | None, str | None]":
    try:
        out = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc)
    return (out.stdout, None) if out.returncode == 0 else (None, (out.stderr or "").strip()[:200])


def read_records_at_ref(root: Path, ref: str) -> "list[tuple[dict, str]]":
    """(record, path) for every schema-1 L1 file in `ref`'s tree, read as git blobs."""
    listing, error = _git(root, ["ls-tree", "-r", "--name-only", ref, "--", closure_record.CLOSURES_DIR.as_posix()])
    if error or not listing:
        return []
    found = []
    for path in sorted(p for p in listing.splitlines() if p.endswith(".json")):
        text, err = _git(root, ["show", f"{ref}:{path}"])
        rec = closure_record.parse_record(text) if text and not err else None
        if rec is not None:
            found.append((rec, path))
    return found


def read_records_in_tree(root: Path) -> "list[tuple[dict, str]]":
    records, _ = closure_record.read_records(root)
    out = []
    for rec in records:
        path = rec.pop("_path")
        out.append((rec, Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
                    if Path(path).is_absolute() else Path(path).as_posix()))
    return out


def pr_number_for(root: Path, main_ref: str, path: str) -> "tuple[int | None, str | None]":
    """The PR that added `path` on `main_ref`, read from the squash commit's `(#N)` subject. (None, reason) when not found."""
    out, error = _git(root, ["log", main_ref, "--diff-filter=A", "--format=%H%x09%s", "--", path])
    if error is not None:
        return None, "git_unavailable"
    for line in (out or "").splitlines():
        match = _PR_SUBJECT_RE.search(line.split("\t", 1)[-1])
        if match:
            return int(match.group(1)), None
    return None, "no_pr"


def _gh(run_command, args: list) -> "tuple[object | None, str | None]":
    return pr_status._gh_json(run_command, args)  # noqa: SLF001 - the one tested gh reader; its failure never reads as empty


def ci_summary(run_command, head_sha: str) -> "tuple[dict | None, str | None]":
    """{total, success, failure, pending} over every check run of `head_sha` (all pages), or (None, error). Skipped and
    neutral count as success; a run not completed is pending; every other conclusion is a failure."""
    runs: list = []
    page = 1
    while True:
        data, error = _gh(run_command, ["api", f"repos/{{owner}}/{{repo}}/commits/{head_sha}/check-runs?per_page=100&page={page}"])
        if error or not isinstance(data, dict) or not isinstance(data.get("check_runs"), list):
            return None, error or "check-runs response has no check_runs list"
        runs.extend(data["check_runs"])
        if len(data["check_runs"]) < 100:
            break
        page += 1
    summary = {"total": len(runs), "success": 0, "failure": 0, "pending": 0}
    for run in runs:
        if run.get("status") != "completed":
            summary["pending"] += 1
        elif run.get("conclusion") in _CI_OK:
            summary["success"] += 1
        else:
            summary["failure"] += 1
    return summary, None


def resolve_approval(run_command, ref: str) -> dict:
    """Resolve one cited `ISSUE#COMMENT` read-only. `{ref, exists, issue, issue_matches, reason}`."""
    parsed = closure_record.parse_approval_ref(ref)
    out = {"ref": ref, "exists": False, "issue": None, "issue_matches": False, "reason": None}
    if parsed is None:
        out["reason"] = "bad_shape"
        return out
    issue, comment = parsed
    data, error = _gh(run_command, ["api", f"repos/{{owner}}/{{repo}}/issues/comments/{comment}"])
    if error or not isinstance(data, dict):
        out["reason"] = _reason(error) if error and NO_FIXTURE in error else "not_found_or_unreadable"
        return out
    match = re.search(r"/issues/(\d+)$", str(data.get("issue_url") or ""))
    out["exists"] = True
    out["issue"] = int(match.group(1)) if match else None
    out["issue_matches"] = out["issue"] == issue
    out["reason"] = None if out["issue_matches"] else "issue_mismatch"
    return out


def _pr_facts(run_command, number: int) -> "tuple[dict, list]":
    missing: list = []
    data, error = _gh(run_command, ["pr", "view", str(number), "--json",
                                    "number,state,mergedAt,mergedBy,mergeCommit,headRefOid,reviews,latestReviews"])
    if error or not isinstance(data, dict):
        return {}, [{"link": "pr", "reason": _reason(error)}]
    merge = data.get("mergeCommit") if isinstance(data.get("mergeCommit"), dict) else {}
    merged_by = data.get("mergedBy") if isinstance(data.get("mergedBy"), dict) else {}
    facts = {
        "state": data.get("state"), "merged_at": data.get("mergedAt"), "merge_sha": merge.get("oid"),
        "merged_by": merged_by.get("login"), "head_sha": data.get("headRefOid"),
        "review_ids": sorted(str(r.get("id")) for r in (data.get("reviews") or []) if isinstance(r, dict) and r.get("id")),
    }
    if facts["head_sha"]:
        ci, ci_error = ci_summary(run_command, facts["head_sha"])
        facts["ci"] = ci
        if ci is None:
            missing.append({"link": "ci", "reason": _reason(ci_error)})
    else:
        facts["ci"] = None
        missing.append({"link": "ci", "reason": "no_head_sha"})
    return facts, missing


def _unrecorded_closes(root: Path, since: str, recorded: set) -> list[dict]:
    """Closes in the working log on or after `since` (YYYY-MM-DD) with no L1 record: the pre-ticket shape."""
    path = Path(root) / TICKETS / "working_log.csv"
    rows: dict[str, dict] = {}
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                tid, ts = row.get("ticket_id"), row.get("timestamp") or ""
                if tid and ts[:10] >= since and tid not in recorded:
                    rows[tid] = row
    except OSError:
        return []
    return [{"closure_id": None, "ticket_id": tid, "tier": None, "close_ts": rows[tid].get("timestamp"), "writer": None,
             "session_ids": [], "seat_roles": {}, "run_ids": [], "gate_verdicts": [], "approval_refs_cited": [],
             "approvals": [], "pr": None, "head_sha": None, "merge_sha": None, "merged_by": None, "merged_at": None,
             "review_ids": [], "ci": None, "l1_paths": [],
             "links": {"ticket": False, "session": False, "pr": False, "ci": False, "decision": False},
             "missing": [{"link": "ticket", "reason": "no_l1"}]} for tid in sorted(rows)]


def build_view(root: Path = Path("."), *, ref: "str | None" = None, main_ref: str = "origin/main", run_command=None,
               unrecorded_since: "str | None" = None) -> list[dict]:
    """The L2 rows, sorted by closure id (rows with no record last, by ticket id)."""
    run_command = run_command or pr_status.default_run_command
    root = Path(root)
    found = read_records_at_ref(root, ref) if ref else read_records_in_tree(root)
    groups: dict[str, list] = {}
    for rec, path in found:
        groups.setdefault(rec["closure_id"], []).append((rec, path))
    pr_cache: dict[int, tuple] = {}
    rows = []
    for cid in sorted(groups):
        entries = sorted(groups[cid], key=lambda e: e[1])
        rec, path = entries[0]
        missing: list = []
        if len(entries) > 1:
            missing.append({"link": "ticket", "reason": "duplicate_record", "paths": [p for _, p in entries]})
        pr, pr_reason = pr_number_for(root, main_ref, path)
        facts: dict = {}
        if pr is None:
            missing.append({"link": "pr", "reason": pr_reason})
        else:
            if pr not in pr_cache:
                pr_cache[pr] = _pr_facts(run_command, pr)
            facts, pr_missing = pr_cache[pr]
            missing.extend(pr_missing)
        approvals = [resolve_approval(run_command, ref_) for ref_ in rec.get("approval_refs_cited") or []]
        for approval in approvals:
            if not (approval["exists"] and approval["issue_matches"]):
                missing.append({"link": "decision", "reason": "approval_unresolved", "ref": approval["ref"],
                                "detail": approval["reason"]})
        resolved = [a for a in approvals if a["exists"] and a["issue_matches"]]
        basis = sorted(({"approval"} if resolved else set()) | ({"review"} if facts.get("review_ids") else set())
                       | ({"merge"} if facts.get("merged_by") else set()))
        ci = facts.get("ci")
        rows.append({
            "closure_id": cid, "ticket_id": rec.get("ticket_id"), "tier": rec.get("tier"), "close_ts": rec.get("close_ts"),
            "writer": rec.get("writer"), "session_ids": rec.get("session_ids") or [], "seat_roles": rec.get("seat_roles") or {},
            "run_ids": rec.get("run_ids") or [], "gate_verdicts": rec.get("gate_verdicts") or [],
            "approval_refs_cited": rec.get("approval_refs_cited") or [], "approvals": approvals,
            "pr": pr, "head_sha": facts.get("head_sha"), "merge_sha": facts.get("merge_sha"),
            "merged_by": facts.get("merged_by"), "merged_at": facts.get("merged_at"),
            "review_ids": facts.get("review_ids") or [], "ci": ci, "l1_paths": [p for _, p in entries],
            "decision_basis": basis,
            "links": {"ticket": True, "session": bool(rec.get("session_ids")), "pr": pr is not None,
                      "ci": bool(ci and ci.get("total")), "decision": bool(basis)},
            "missing": sorted(missing, key=lambda m: (m["link"], m["reason"], m.get("ref", ""))),
        })
    if unrecorded_since:
        rows.extend(_unrecorded_closes(root, unrecorded_since, {r["ticket_id"] for r in rows}))
    return rows


def render_jsonl(rows: list[dict]) -> str:
    return "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in rows)


def e5_chains(rows: list[dict], since: str, n: int = 10) -> dict:
    """The first `n` merged closes with a record after `since`, by close_ts then closure id (chosen by time, never by
    outcome), with a complete/incomplete verdict per chain and every missing link named. The share is reported, not tuned."""
    eligible = sorted((r for r in rows if r.get("closure_id") and r.get("merged_at") and (r.get("close_ts") or "") >= since),
                      key=lambda r: (r["close_ts"], r["closure_id"]))[:n]
    chains = []
    for r in eligible:
        absent = sorted(k for k, ok in r["links"].items() if not ok)
        chains.append({"closure_id": r["closure_id"], "complete": not absent, "missing_links": absent,
                       "reasons": [m for m in r["missing"]]})
    complete = sum(1 for c in chains if c["complete"])
    return {"since": since, "requested": n, "found": len(chains), "complete": complete,
            "share_complete": (complete / len(chains)) if chains else None, "chains": chains}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "e5"):
        p = sub.add_parser(name)
        p.add_argument("--ref", default=None, help="read L1 files from this git ref (default: the working tree)")
        p.add_argument("--main-ref", default="origin/main", help="the ref whose history gives each record's PR number")
        p.add_argument("--gh-fixture", default=None, help="answer gh from this directory (offline, deterministic)")
        p.add_argument("--unrecorded-since", default=None, metavar="YYYY-MM-DD",
                       help="also list working-log closes since this date that have no record")
        p.add_argument("--out", default=None, help="write here instead of stdout")
        if name == "e5":
            p.add_argument("--since", required=True, help="ISO timestamp: only closes at or after it")
            p.add_argument("--n", type=int, default=10)
    args = ap.parse_args(argv)
    run_command = fixture_runner(Path(args.gh_fixture)) if args.gh_fixture else None
    rows = build_view(Path("."), ref=args.ref, main_ref=args.main_ref, run_command=run_command,
                      unrecorded_since=args.unrecorded_since)
    text = render_jsonl(rows) if args.cmd == "build" else json.dumps(e5_chains(rows, args.since, args.n), sort_keys=True,
                                                                       indent=2) + "\n"
    if args.out:
        Path(args.out).write_bytes(text.encode("utf-8"))
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
