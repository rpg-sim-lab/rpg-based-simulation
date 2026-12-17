#!/usr/bin/env python3
"""tools/agent-monitoring/closure_integration.py: L3, the integration rows a week close appends
(TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS).

For every closure whose PR has merged and that has no integration row yet, append one row to
`agent-working/agent-monitoring/data/<week being closed>/closure_integration.jsonl`: the merge facts and the CI result
read from GitHub by the L2 build (closure_view.py) against the main ref. It rides the week-close or retro PR like any
other change; no post-merge bot writes to main.

Rules:
- Append-only: no line is ever rewritten. A closure with a row anywhere (any week's file) is not appended again.
- A closure whose PR has not merged, or whose facts could not be read, is skipped and picked up by a later close.
  Catch-up rows land in the file of the week then being closed, with `close_week` naming the week the close happened in.
- Never raises. A failure (no gh, no main ref, a locked file) is one warning and `error` in the result; the week
  close's own fold, already done, is untouched and its exit code unchanged.
- Rows are ordered by closure id and written with sorted keys. `check_attempts` (the run-attempt count) is not read: it
  needs the Actions API, which the L2 build does not call; `ci` carries the check-run counts for the final head.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import closure_view  # noqa: E402
from writer import write_lines  # noqa: E402

FILE_NAME = "closure_integration.jsonl"


def _close_week(close_ts: "str | None") -> "str | None":
    try:
        return datetime.fromisoformat(str(close_ts).replace("Z", "+00:00")).strftime("%G-W%V")
    except ValueError:
        return None


def existing_keys(data_dir: Path) -> set:
    """`(closure_id, merge_sha)` of every integration row in every week directory."""
    keys = set()
    for path in sorted(Path(data_dir).glob(f"*/{FILE_NAME}")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                keys.add((row.get("closure_id"), row.get("merge_sha")))
    return keys


def integration_row(view_row: dict) -> dict:
    return {
        "closure_id": view_row["closure_id"], "ticket_id": view_row["ticket_id"], "close_week": _close_week(view_row.get("close_ts")),
        "pr": view_row["pr"], "merge_sha": view_row["merge_sha"], "merged_by": view_row["merged_by"],
        "merged_at": view_row["merged_at"], "final_head_sha": view_row["head_sha"], "ci_result": view_row["ci"],
        "review_ids": view_row["review_ids"],
    }


def append_for_week(week: str, data_dir: Path, root: Path = Path("."), *, ref: str = "origin/main", run_command=None) -> dict:
    """Append the integration rows due at the close of `week`. Never raises. `{appended, already, pending, error}`."""
    result = {"appended": 0, "already": 0, "pending": 0, "error": None}
    try:
        rows = closure_view.build_view(Path(root), ref=ref, main_ref=ref, run_command=run_command)
        done = existing_keys(data_dir)
        due = []
        for row in rows:
            merged = bool(row.get("merged_at") and row.get("merge_sha") and row.get("pr") is not None)
            close_week = _close_week(row.get("close_ts"))
            if not merged or close_week is None or close_week > week:
                result["pending"] += 1
            elif (row["closure_id"], row["merge_sha"]) in done:
                result["already"] += 1
            else:
                due.append(integration_row(row))
        if due:
            target = Path(data_dir) / week / FILE_NAME
            target.parent.mkdir(parents=True, exist_ok=True)
            lines = [json.dumps(r, sort_keys=True, separators=(",", ":")) for r in sorted(due, key=lambda r: r["closure_id"])]
            if write_lines(target, lines):
                result["appended"] = len(due)
            else:
                result["error"] = f"append to {target} failed"
    except Exception as exc:  # noqa: BLE001 - an L3 failure must never fail a week close
        result["error"] = f"{type(exc).__name__}: {exc}"
    if result["error"]:
        print(f"WARNING: closure integration append for {week} skipped: {result['error']}", file=sys.stderr)
    return result
