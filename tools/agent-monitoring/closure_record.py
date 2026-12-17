#!/usr/bin/env python3
"""tools/agent-monitoring/closure_record.py: L1, the closure record (TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS).

One small JSON file per ticket close, written in the branch so it reaches the PR's tree:
`agent-working/agent-monitoring/closures/<ISO week of close_ts>/<ticket_id>.c1.json`. It holds what was known at close
(ticket, tier, sessions and roles, run ids, gate verdicts and their latest outcomes, cited approval refs) and never a
PR number, head SHA or CI fact (plan §29a: no self-reference). Those come later, from GitHub (L2) and week close (L3).

Rules:
- Create-only. `write_for_close` refuses (returns `exists`) when ANY `closures/*/<ticket_id>.c*.json` is already
  present, in any week, then creates the file with `os.link` from a tmp file so a racing writer cannot overwrite.
  In this ticket N is always 1; a redone close (`supersedes`) is not built.
- Never raises. Every failure returns `failed` after one `WARNING: closure record ...` line on stderr; the caller's
  close goes on (dispatch condition a). The caller's exit code never depends on this module.
- `approval_refs_cited` is shape-checked (`ISSUE#COMMENT`) and nothing more: a cited ref is not an approval until L2
  resolves it. Nothing here claims otherwise.
- Gate verdicts and their outcomes are read across ALL weeks (bare per-week files plus per-id shards): a verdict
  written in one week can get its outcome in a later one. The latest outcome per verdict id wins.
- Readers tolerate absence: a missing directory, an unparseable file, an unknown schema are counted, never raised.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_REPO_ROOT_STR = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT_STR not in sys.path:
    sys.path.append(_REPO_ROOT_STR)
from monitoring_shard_paths import shard_paths  # noqa: E402
from session_role import resolve_session_role  # noqa: E402
from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

SCHEMA = 1
CLOSURES_DIR = AGENT_MONITORING / "closures"
WRITTEN, EXISTS, FAILED = "written", "exists", "failed"
WRITERS = ("hand", "pipeline")
_TICKET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_APPROVAL_RE = re.compile(r"^([0-9]+)#([0-9]+)$")
_MERGE_BASE_TIMEOUT_S = 5


def closure_id(ticket_id: str, n: int = 1) -> str:
    return f"{ticket_id}#c{n}"


def parse_approval_ref(ref: object) -> "tuple[int, int] | None":
    """(issue number, comment id) for an `ISSUE#COMMENT` string, else None. Shape only: not a verification."""
    match = _APPROVAL_RE.match(ref) if isinstance(ref, str) else None
    return (int(match.group(1)), int(match.group(2))) if match else None


def normalise_approval_refs(refs) -> list[str]:
    """Sorted, de-duplicated, shape-valid refs. Malformed entries are dropped (the hand tool refuses them earlier)."""
    return sorted({r for r in (refs or ()) if parse_approval_ref(r)})


def _iso_week(now: datetime) -> str:
    return now.strftime("%G-W%V")


def find_for_ticket(root: Path, ticket_id: str) -> list[Path]:
    """Every `closures/*/<ticket_id>.c*.json` under `root`, across all weeks, sorted."""
    base = Path(root) / CLOSURES_DIR
    if not base.is_dir():
        return []
    return sorted(base.glob(f"*/{ticket_id}.c*.json"))


def _read_jsonl(path: Path) -> list[dict]:
    rows = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    except OSError:
        pass
    return rows


def collect_gate_verdicts(ticket_id: str, data_root: Path) -> list[dict]:
    """The ticket's gate verdicts with the latest outcome per verdict id, read across every week directory.

    A verdict row has no `row_kind`; an outcome row has `row_kind == "outcome"` and the verdict's id (it carries no ticket
    id), so outcomes are joined by id, and an outcome in a later week than its verdict is found. Sorted by id."""
    verdicts: dict[str, dict] = {}
    outcomes: dict[str, tuple[str, str]] = {}
    for path in shard_paths(Path(data_root), "gate_verdicts"):
        for row in _read_jsonl(path):
            gv = row.get("gate_verdict_id")
            if not isinstance(gv, str) or not gv:
                continue
            kind = row.get("row_kind")
            if kind is None and row.get("ticket_id") == ticket_id:
                verdicts[gv] = row
            elif kind == "outcome" and isinstance(row.get("outcome"), str):
                ts = str(row.get("ts") or "")
                if gv not in outcomes or ts >= outcomes[gv][0]:
                    outcomes[gv] = (ts, row["outcome"])
    return [
        {"gate_verdict_id": gv, "gate_id": row.get("gate_id"), "verdict": row.get("verdict"),
         "outcome": outcomes[gv][1] if gv in outcomes else None}
        for gv, row in sorted(verdicts.items())
    ]


def _merge_base(root: Path) -> "str | None":
    try:
        out = subprocess.run(["git", "merge-base", "HEAD", "origin/main"], cwd=str(root), capture_output=True,
                             text=True, timeout=_MERGE_BASE_TIMEOUT_S, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    sha = out.stdout.strip()
    return sha if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", sha) else None


def build_record(ticket_id: str, tier: str, writer: str, *, close_ts: str, session_ids, run_ids, gate_verdicts,
                 approval_refs, base_sha: "str | None") -> dict:
    sessions = sorted({s for s in session_ids if isinstance(s, str) and s})
    return {
        "schema": SCHEMA,
        "closure_id": closure_id(ticket_id),
        "ticket_id": ticket_id,
        "tier": tier,
        "close_ts": close_ts,
        "base_sha": base_sha,
        "session_ids": sessions,
        "seat_roles": {s: resolve_session_role(s) for s in sessions},
        "run_ids": sorted({r for r in run_ids if isinstance(r, str) and r}),
        "gate_verdicts": gate_verdicts,
        "approval_refs_cited": normalise_approval_refs(approval_refs),
        "supersedes": None,
        "writer": writer,
    }


def _create_only(final: Path, payload: bytes) -> str:
    final.parent.mkdir(parents=True, exist_ok=True)
    tmp = final.parent / f".{final.name}.{os.getpid()}.tmp"
    try:
        tmp.write_bytes(payload)
        try:
            os.link(tmp, final)
        except FileExistsError:
            return EXISTS
        return WRITTEN
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


def write_for_close(ticket_id: str, tier: str, writer: str, *, root: Path = Path("."), session_ids=(), run_ids=(),
                    approval_refs=(), data_root: "Path | None" = None, now: "datetime | None" = None) -> str:
    """Write the ticket's one closure record. Returns `written`, `exists` or `failed`; never raises."""
    try:
        if not _TICKET_RE.match(ticket_id or "") or ".." in ticket_id:
            print(f"WARNING: closure record not written: unusable ticket id {ticket_id!r}", file=sys.stderr)
            return FAILED
        if writer not in WRITERS:
            print(f"WARNING: closure record not written: unknown writer {writer!r}", file=sys.stderr)
            return FAILED
        root = Path(root)
        if find_for_ticket(root, ticket_id):
            return EXISTS
        moment = now or datetime.now(timezone.utc)
        record = build_record(
            ticket_id, tier, writer,
            close_ts=moment.isoformat(timespec="seconds").replace("+00:00", "Z"),
            session_ids=session_ids, run_ids=run_ids, approval_refs=approval_refs, base_sha=_merge_base(root),
            gate_verdicts=collect_gate_verdicts(ticket_id, data_root if data_root is not None else root / AGENT_MONITORING / "data"),
        )
        final = root / CLOSURES_DIR / _iso_week(moment) / f"{ticket_id}.c1.json"
        payload = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode("utf-8")
        return _create_only(final, payload)
    except Exception as exc:  # noqa: BLE001 - a closure record must never fail a close
        print(f"WARNING: closure record not written for {ticket_id}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return FAILED


def parse_record(text: str) -> "dict | None":
    """The record in one file's text when it is a schema-1 object with a closure_id, else None (never raises)."""
    try:
        rec = json.loads(text)
    except ValueError:
        return None
    if not isinstance(rec, dict) or rec.get("schema") != SCHEMA or not isinstance(rec.get("closure_id"), str):
        return None
    return rec


def read_records(root: Path) -> "tuple[list[dict], int]":
    """(records, skipped): every parseable schema-1 record under `root`, sorted by closure_id then path, and how many
    files were skipped (unparseable, not an object, or an unknown schema). A missing directory is ([], 0)."""
    base = Path(root) / CLOSURES_DIR
    records: list[tuple[str, str, dict]] = []
    skipped = 0
    for path in sorted(base.glob("*/*.json")) if base.is_dir() else []:
        try:
            rec = parse_record(path.read_text(encoding="utf-8"))
        except OSError:
            rec = None
        if rec is None:
            skipped += 1
            continue
        records.append((rec["closure_id"], path.as_posix(), {**rec, "_path": path.as_posix()}))
    return [r for _, _, r in sorted(records, key=lambda t: (t[0], t[1]))], skipped
