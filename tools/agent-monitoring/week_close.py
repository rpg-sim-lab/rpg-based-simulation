#!/usr/bin/env python3
"""Explicit week close: fold a *finished* ISO week's monitoring shards into the three canonical
`runs.jsonl` / `events.jsonl` / `tools.jsonl` files, plus that week's pending working_log shards into
`agent-working/tickets/working_log.csv` (TCK-20261001-MONITORING-WEEK-CLOSE-COMMAND).

Why it exists: `generate_retro.py` calling `monitoring_consolidation.consolidate_all()` was the only
automatic consolidation trigger. The retro is becoming read-only, so closing a week is now a
deliberate, on-demand step (`make agent-monitoring-close-week WEEK=2026-W40`), made visible by a
report-only nudge (`week_close_nudge.py`) rather than scheduled.

Rules:
- Refuses the current ISO week and any week that has not ended (a week is finished once today is after
  its Sunday), and any malformed week id. Refusal touches nothing and exits 2.
- Deterministic and non-reordering: a kind with no shard file is not touched at all (real canonical
  files are not in ts order, so re-sorting an already-consolidated week would reorder it). Otherwise the
  canonical file's existing lines stay where they are and the new shard lines, exact-line de-duplicated
  against it and each other, are appended ordered by (`ts`, `seq`), unparseable lines last.
- Idempotent: a second close finds no shard and rewrites nothing. The write is tmp-file +
  `os.replace`; shards are deleted only after that succeeds, and a crash between the two is healed by
  the next close because exact duplicates are dropped.
- Late-shard policy: a shard for an already-closed week that arrives later (a branch merging after its
  week ended) is folded by the next close of that week, like any other shard.
- Main-checkout tools rows: a session launched in the main checkout writes `main.tools.jsonl`, which no PR carries. A close run
  from a worktree reads that file (read-only) from the main checkout, found through `git rev-parse --git-common-dir`, and appends
  the week's rows missing from the canonical `tools.jsonl` (full-row identity dedup). A close run in the main checkout itself
  folds it as an ordinary shard. Host u24desktop's main checkout is another host and is not swept.
- working_log rows go through `working_log_writer.consolidate_pending_rows(week=...)`, the CSV's single
  writer; this module never opens `agent-working/tickets/working_log.csv` itself.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hand_closure_time as hct  # noqa: E402
from monitoring_consolidation import (  # noqa: E402
    DEFAULT_DATA_DIR,
    JSONL_KINDS,
    _default_csv_path_for,
)

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

#: The append-only kinds that are not runs, events or tools: written per branch like those
#: (TCK-20261222-SHARED-WEEKLY-MONITORING-FILES-CONFLICT-OPEN-PRS), and swept from the main checkout.
APPEND_ONLY_KINDS = ("manual_actions", "reset_boundary", "governing_edits", "role_boundary", "context_over", "precompact")

#: What a week close folds: the three canonical kinds, the gate-verdict ledger and the append-only kinds, so a closed week
#: leaves no per-batch shard of any family that has them (TCK-20261015-WEEK-CLOSE-ALL-SHARD-KINDS-AND-VOID-ROW).
CLOSE_KINDS = (*JSONL_KINDS, "gate_verdicts", *APPEND_ONLY_KINDS)
import closure_integration  # noqa: E402
import monitoring_store_export as store_export  # noqa: E402
from monitoring_shard_paths import (  # noqa: E402
    per_identifier_shard_paths,
    read_week_paths,
    store_checkout,
)
from monitoring_store import is_store_export  # noqa: E402
from working_log_writer import consolidate_pending_rows  # noqa: E402

try:  # the weekly doc drift report is advisory: a missing module only drops the report, never the close
    from gate_checks import doc_drift  # noqa: E402
except ImportError:  # pragma: no cover - the module ships in the same tree
    doc_drift = None

_WEEK_RE = re.compile(r"^(\d{4})-W(\d{2})$")


class WeekCloseError(Exception):
    """A refusal (bad id, unfinished week, missing directory). Nothing was written."""


def week_end(week: str) -> date:
    """The Sunday that ends ISO week `week` ("2026-W40")."""
    m = _WEEK_RE.match(week or "")
    if not m:
        raise WeekCloseError(f"not an ISO week id (expected YYYY-Www): {week!r}")
    try:
        monday = date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)
    except ValueError as exc:
        raise WeekCloseError(f"not a real ISO week: {week!r} ({exc})") from exc
    return monday + timedelta(days=6)


def is_finished(week: str, today: date) -> bool:
    return today > week_end(week)


def _sort_key(indexed: tuple[int, str]):
    idx, line = indexed
    try:
        rec = json.loads(line)
        ts = rec.get("ts") or rec.get("start_ts") or rec.get("end_ts") or ""
        seq = rec.get("seq")
        return (0, str(ts), seq if isinstance(seq, int) else 0, idx)
    except (ValueError, AttributeError):
        return (1, "", 0, idx)  # unparseable: last, original order


def _fold_kind(week_dir: Path, kind: str) -> dict:
    """Fold this kind's shard files into the canonical file. A kind with no shard file is skipped
    entirely: real canonical files are not in ts order today, so re-sorting an already-consolidated
    week would reorder it. Existing canonical lines keep their existing order; only the new shard
    lines are exact-line de-duplicated (against the canonical file and each other) and appended,
    ordered by (ts, seq)."""
    canonical = week_dir / f"{kind}.jsonl"
    shards = [p for p in per_identifier_shard_paths(week_dir, kind) if not is_store_export(p)]
    if not shards:
        return {"shard_files": 0, "lines_in": 0, "lines_out": 0, "duplicates_dropped": 0, "rewrote_canonical": False}
    existing_text = canonical.read_text(encoding="utf-8") if canonical.exists() else ""
    existing = [ln for ln in existing_text.splitlines() if ln.strip()]
    shard_lines = []
    for f in shards:
        shard_lines.extend(ln for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip())
    seen = set(existing)
    fresh = []
    for ln in shard_lines:
        if ln not in seen:
            seen.add(ln)
            fresh.append(ln)
    appended = [ln for _, ln in sorted(enumerate(fresh), key=_sort_key)]
    new_text = existing_text if existing_text.endswith("\n") or not existing_text else existing_text + "\n"
    new_text += "".join(ln + "\n" for ln in appended)
    changed = new_text != existing_text
    if changed:
        tmp = canonical.with_name(canonical.name + ".closing")
        tmp.write_text(new_text, encoding="utf-8")
        os.replace(tmp, canonical)
    for f in shards:
        f.unlink()
    return {
        "shard_files": len(shards),
        "lines_in": len(existing) + len(shard_lines),
        "lines_out": len(existing) + len(appended),
        "duplicates_dropped": len(shard_lines) - len(appended),
        "rewrote_canonical": bool(changed),
    }


#: The branch key the hook gives a session launched in the main checkout (`main.tools.jsonl`). No PR branch carries that file, so
#: a worktree's week close pulls it in (TCK-20261016-TOOLS-HOOK-LOADED-AND-LATE-ROWS-FLUSH).
MAIN_CHECKOUT_TOOLS_SHARD = "main.tools.jsonl"
_UNSET = object()


def find_main_checkout(data_dir: Path) -> Path | None:
    """The main worktree, one level above `git rev-parse --git-common-dir`, when `data_dir` belongs to a different checkout; else None."""
    cwd = Path(data_dir).resolve().parent
    try:
        out = []
        for flag in ("--git-common-dir", "--show-toplevel"):
            proc = subprocess.run(["git", "rev-parse", flag], cwd=cwd, capture_output=True, text=True, timeout=10)
            if proc.returncode != 0 or not proc.stdout.strip():
                return None
            out.append(proc.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None
    common = Path(out[0]) if Path(out[0]).is_absolute() else (cwd / out[0])
    main = common.resolve().parent
    return main if main != Path(out[1]).resolve() and main.is_dir() else None


def _identity(line: str) -> str | None:
    """Full-row identity: the parsed row re-serialised with sorted keys, so spacing or key order never hides a duplicate."""
    try:
        rec = json.loads(line)
    except ValueError:
        return None
    return json.dumps(rec, sort_keys=True, separators=(",", ":")) if isinstance(rec, dict) else None


def _sweep_file(src: Path, canonical: Path) -> dict:
    """Append `src`'s rows that `canonical` lacks (full-row identity; torn or blank lines skipped) to `canonical`. Read-only on `src`."""
    result = {"swept": 0, "duplicates_dropped": 0, "skipped": None}
    existing_text = canonical.read_text(encoding="utf-8") if canonical.exists() else ""
    seen = {i for i in (_identity(ln) for ln in existing_text.splitlines() if ln.strip()) if i}
    fresh = []
    for ln in src.read_text(encoding="utf-8", errors="replace").splitlines():
        ident = _identity(ln) if ln.strip() else None
        if ident is None:
            continue  # blank or torn
        if ident in seen:
            result["duplicates_dropped"] += 1
            continue
        seen.add(ident)
        fresh.append(ln.strip())
    if not fresh:
        return result
    appended = [ln for _, ln in sorted(enumerate(fresh), key=_sort_key)]
    new_text = existing_text if existing_text.endswith("\n") or not existing_text else existing_text + "\n"
    new_text += "".join(ln + "\n" for ln in appended)
    tmp = canonical.with_name(canonical.name + ".closing")
    tmp.write_text(new_text, encoding="utf-8")
    os.replace(tmp, canonical)
    result["swept"] = len(appended)
    return result


def sweep_main_checkout_tools(week: str, week_dir: Path, main_checkout: object = _UNSET) -> dict:
    """Append the main checkout's `main.tools.jsonl` rows for `week` to this checkout's canonical `tools.jsonl`.

    Strictly read-only on the main checkout (never truncated, rewritten or staged). Only the week being closed. Rows already in the
    canonical file (or repeated in the sweep) are dropped by full-row identity; a torn line is skipped. Idempotent. Never raises.
    """
    result = {"swept": 0, "duplicates_dropped": 0, "skipped": None}
    try:
        main = find_main_checkout(Path(week_dir).parent) if main_checkout is _UNSET else main_checkout
        if main is None:
            result["skipped"] = "no separate main checkout (this is the main checkout, or git cannot say)"
            return result
        src = Path(main) / AGENT_MONITORING / "data" / week / MAIN_CHECKOUT_TOOLS_SHARD
        if not src.is_file():
            result["skipped"] = f"no {MAIN_CHECKOUT_TOOLS_SHARD} for {week} in the main checkout"
            return result
        result = _sweep_file(src, Path(week_dir) / "tools.jsonl")
    except Exception as exc:  # noqa: BLE001 - a sweep problem never fails a week close
        result["skipped"] = f"sweep failed: {type(exc).__name__}: {exc}"
    return result


#: Append-only kinds a session in the main checkout writes to files no PR branch carries: `main.<kind>.jsonl`, and the bare
#: `<kind>.jsonl` of an older checkout (TCK-20261110-WEEK-CLOSE-SWEEPS-MAIN-CHECKOUT-NON-TOOL-SHARDS). Swept the same way
#: as `main.tools.jsonl`.
MAIN_CHECKOUT_APPEND_ONLY_KINDS = APPEND_ONLY_KINDS


def sweep_main_checkout_append_only(week: str, week_dir: Path, main_checkout: object = _UNSET) -> dict:
    """Per kind in MAIN_CHECKOUT_APPEND_ONLY_KINDS: append the main checkout's `<kind>.jsonl` and `main.<kind>.jsonl` rows for
    `week` that this checkout's `<kind>.jsonl` lacks. Same rules as the tools sweep: read-only on the main checkout, only the week being closed, full-row
    identity, torn lines skipped, idempotent, never raises. Returns {kind: {"swept", "duplicates_dropped", "skipped"}}."""
    results = {}
    try:
        main = find_main_checkout(Path(week_dir).parent) if main_checkout is _UNSET else main_checkout
    except Exception as exc:  # noqa: BLE001
        main, why = None, f"sweep failed: {type(exc).__name__}: {exc}"
    else:
        why = "no separate main checkout (this is the main checkout, or git cannot say)"
    for kind in MAIN_CHECKOUT_APPEND_ONLY_KINDS:
        result = {"swept": 0, "duplicates_dropped": 0, "skipped": None}
        try:
            if main is None:
                result["skipped"] = why
            else:
                folder = Path(main) / AGENT_MONITORING / "data" / week
                sources = [p for p in (folder / f"{kind}.jsonl", folder / f"main.{kind}.jsonl") if p.is_file()]
                if not sources:
                    result["skipped"] = f"no {kind}.jsonl or main.{kind}.jsonl for {week} in the main checkout"
                reasons = []
                for src in sources:  # one source that fails never costs the other
                    try:
                        part = _sweep_file(src, Path(week_dir) / f"{kind}.jsonl")
                    except Exception as exc:  # noqa: BLE001
                        reasons.append(f"sweep of {src.name} failed: {type(exc).__name__}: {exc}")
                        continue
                    result["swept"] += part["swept"]
                    result["duplicates_dropped"] += part["duplicates_dropped"]
                    if part["skipped"]:
                        reasons.append(f"{src.name}: {part['skipped']}")
                if reasons:
                    result["skipped"] = "; ".join(reasons)
        except Exception as exc:  # noqa: BLE001 - a sweep problem never fails a week close
            result["skipped"] = f"sweep failed: {type(exc).__name__}: {exc}"
        results[kind] = result
    return results


def _previous_week(week: str) -> str:
    year, number = (int(x) for x in _WEEK_RE.match(week).groups())
    iso = (date.fromisocalendar(year, number, 1) - timedelta(days=7)).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def _week_rows(data_dir: Path, week: str, kind: str) -> list[dict]:
    return [r for path in read_week_paths(Path(data_dir) / week, kind) for r in hct._read_jsonl(path)]


def rederive_week_durations(week: str, week_dir: Path) -> dict:
    """Re-derive the `unknown` durations of this week's hand closures from the tool rows present now
    (TCK-20261021-HAND-CLOSURE-DURATION-FROM-LAST-ACTIVITY-AND-WEEK-CLOSE-REDERIVE).

    Replays `hand_closure_time.resolve()` for each hand run row with `duration_source: unknown` and a session id, oldest closure first, with
    the session's unattributed rows of this and the previous week and the session's earlier hand closures. A run that now resolves
    `tool_activity` is rewritten in place (`start_ts`, `end_ts`, `duration_s`, `duration_source`, `claim_peers`, `closed_ts` when anchored)
    and marked `duration_rederived: "week_close"`; `declared` and `tool_activity` rows are never touched, and cost fields are not
    re-derived. Because the rewrite changes `start_ts`, an old `unknown` row for the same `(run_id, execution_id)` (a late shard folded
    in by a re-close) would count as a second run under `run_dedup`: it is dropped, and only that row. When one execution holds several
    unknown rows (a checkpoint line and the final line), only the latest closure may be re-derived, and when it is its unknown siblings
    are dropped, so one execution ends as one run row; if the latest does not resolve, the group is left untouched. Idempotent; never raises.
    """
    result = {"rederived": 0, "stale_dropped": 0, "skipped": None}
    try:
        canonical = Path(week_dir) / "runs.jsonl"
        if not canonical.is_file():
            return result
        data_dir = Path(week_dir).parent
        lines = canonical.read_text(encoding="utf-8").splitlines()
        parsed = []
        for ln in lines:
            try:
                rec = json.loads(ln)
            except ValueError:
                rec = None
            parsed.append(rec if isinstance(rec, dict) else None)
        rederived_ids = {(r.get("run_id"), r.get("execution_id")) for r in parsed if r and r.get("duration_rederived")}
        tool_rows = [r for w in (_previous_week(week), week) for r in _week_rows(data_dir, w, "tools")]
        all_hand_runs = [r for w in (_previous_week(week), week) for r in _week_rows(data_dir, w, "runs")
                         if r.get("execution_mode") == "hand" and r.get("session_id")]
        by_session: dict[str, list[dict]] = {}
        for r in tool_rows:
            if r.get("run_id") is None and r.get("session_id") and hct._parse(r.get("ts")):
                by_session.setdefault(r["session_id"], []).append(r)
        for rows in by_session.values():
            rows.sort(key=lambda r: r["ts"])
        ends_by_session: dict[str, list[tuple[str, tuple]]] = {}  # session -> (end_ts, (run_id, execution_id)) of its hand closures
        for r in all_hand_runs:
            if hct._parse(r.get("end_ts")):
                ends_by_session.setdefault(r["session_id"], []).append((r["end_ts"], (r.get("run_id"), r.get("execution_id"))))

        def closure_of(rec: dict) -> str:
            return rec.get("closed_ts") or rec.get("end_ts") or ""

        candidates = sorted(
            (i for i, r in enumerate(parsed) if r and r.get("execution_mode") == "hand" and r.get("duration_source") == "unknown"
             and r.get("session_id") and (r.get("run_id"), r.get("execution_id")) not in rederived_ids and hct._parse(closure_of(r))),
            key=lambda i: hct._parse(closure_of(parsed[i])))
        drop = set()
        for i, r in enumerate(parsed):
            if r and r.get("duration_source") == "unknown" and (r.get("run_id"), r.get("execution_id")) in rederived_ids:
                drop.add(i)
        # One execution can hold several unknown rows (a checkpoint line and the final line). Re-derive only the LATEST closure's row, the one
        # that carries the final state, and drop its unknown siblings only when that succeeds; a sibling's own end never counts as a
        # prior closure of the same execution.
        groups: dict[tuple, list[int]] = {}
        for i in candidates:
            groups.setdefault((parsed[i].get("run_id"), parsed[i].get("execution_id")), []).append(i)
        done_ids: dict[tuple, int] = {}
        for key, members in sorted(groups.items(), key=lambda kv: hct._parse(closure_of(parsed[kv[1][-1]]))):
            i = members[-1]  # only the group's latest closure (the one carrying the final state) may survive; no fallback to an earlier row
            rec = parsed[i]
            sid, closure = rec["session_id"], closure_of(rec)
            prior = [e for e, k in ends_by_session.get(sid, []) if k != key and hct._parse(e) < hct._parse(closure)]
            res = hct.resolve(closure, None, None, sid, by_session.get(sid, []), prior)
            if res.duration_source != hct.TOOL_ACTIVITY:
                continue
            rec.update({"start_ts": res.start_ts, "end_ts": res.end_ts, "duration_source": hct.TOOL_ACTIVITY,
                        "claim_peers": res.claim_peers, "duration_rederived": "week_close"})
            rec["duration_s"] = int((hct._parse(res.end_ts) - hct._parse(res.start_ts)).total_seconds())
            if res.closed_ts:
                rec["closed_ts"] = res.closed_ts
            ends_by_session[sid] = [(e, k) for e, k in ends_by_session.get(sid, []) if k != key] + [(res.end_ts, key)]
            done_ids[key] = i
            drop.update(m for m in members if m != i)
        result["rederived"] = len([i for i in done_ids.values() if i not in drop])
        if not result["rederived"] and not drop:
            return result
        out = []
        for i, ln in enumerate(lines):
            if i in drop:
                result["stale_dropped"] += 1
                continue
            out.append(json.dumps(parsed[i], separators=(",", ":")) if i in candidates and parsed[i].get("duration_rederived") else ln)
        tmp = canonical.with_name(canonical.name + ".closing")
        tmp.write_text("".join(x + "\n" for x in out), encoding="utf-8")
        os.replace(tmp, canonical)
    except Exception as exc:  # noqa: BLE001 - a re-derivation problem never fails a week close
        result["skipped"] = f"re-derivation failed: {type(exc).__name__}: {exc}"
    return result


def close_week(week: str, data_dir: Path = DEFAULT_DATA_DIR, today: date | None = None, main_checkout: object = _UNSET,
               integration_runner=None) -> dict:
    today = today or date.today()
    if not is_finished(week, today):
        raise WeekCloseError(
            f"refusing to close {week}: it ends {week_end(week).isoformat()} and today is "
            f"{today.isoformat()} (only a finished ISO week can be closed)"
        )
    week_dir = Path(data_dir) / week
    # this host's `store`-mode rows of the week go into git first, so a week only the store holds can be closed
    checkout = store_checkout(Path(data_dir))
    exported = store_export.export(checkout, [week]) if checkout else {"written": [], "refused": [], "errors": []}
    if not week_dir.is_dir():
        raise WeekCloseError(f"no such week directory: {week_dir}")
    result: dict = {kind: _fold_kind(week_dir, kind) for kind in CLOSE_KINDS}
    result["store_export"] = store_export.report(exported)
    result["store_export_failed"] = bool(exported["refused"] or exported["errors"])
    result["main_checkout_tools"] = sweep_main_checkout_tools(week, week_dir, main_checkout)
    result["main_checkout_append_only"] = sweep_main_checkout_append_only(week, week_dir, main_checkout)
    result["durations"] = rederive_week_durations(week, week_dir)
    result["working_log"] = consolidate_pending_rows(
        data_root=Path(data_dir), csv_path=_default_csv_path_for(Path(data_dir)), week=week
    )
    # TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS: L3, the closure integration rows. Opt-in by argument so a bare
    # close_week() never reaches git or gh; main() passes the real runner. It never raises and never changes the fold above.
    if integration_runner is not None:
        try:
            result["integration"] = integration_runner(week, Path(data_dir))
        except Exception as exc:  # noqa: BLE001 - the fold is done; an L3 failure only warns
            result["integration"] = {"appended": 0, "already": 0, "pending": 0, "error": f"{type(exc).__name__}: {exc}"}
            print(f"WARNING: closure integration append for {week} skipped: {result['integration']['error']}", file=sys.stderr)
    return result


def doc_drift_summary(root: Path | None = None) -> list[str]:
    """Weekly doc drift report (TCK-20261108-DOC-EVIDENCE-FIELDS-AND-DRIFT-REPORT, owner question Q5): report-only lines,
    HEAD of the checkout the close runs in, resolved and printed as a full SHA. It never raises and never changes the exit
    status; any failure becomes one line saying so."""
    try:
        if doc_drift is None:
            return ["doc drift report skipped: tools/gate_checks/doc_drift.py is not importable"]
        repo = doc_drift.Repo(root or Path.cwd(), "HEAD")
        if not repo.resolve():
            return ["doc drift report skipped: HEAD does not resolve"]
        report = doc_drift.drift_report(repo)
        counts = ", ".join(f"{k}={v}" for k, v in report["counts"].items())
        lines = [f"doc drift report (advisory) at {report['pin']}: {counts}; docs without any evidence field: {report['docs_without_fields']}"]
        lines += [f"  {line}" for line in doc_drift.advisory_lines(report)[:10]]
        return lines
    except Exception as exc:  # noqa: BLE001 - report-only
        return [f"doc drift report skipped: {type(exc).__name__}: {exc}"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Fold a finished ISO week's monitoring shards into canonical files.")
    ap.add_argument("--week", required=True, help="ISO week id, e.g. 2026-W40")
    ap.add_argument("--data-dir", default=None, help="Override agent-working/agent-monitoring/data/ (testing).")
    ap.add_argument("--today", default=None, help="Override today's date, YYYY-MM-DD (testing).")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-integration", action="store_true",
                    help="skip the closure integration (L3) append, which reads origin/main and GitHub")
    args = ap.parse_args(argv)
    # L3 reads git and gh, so it is off for a test data root (--data-dir) and when asked (--no-integration)
    runner = None if args.no_integration or args.data_dir else closure_integration.append_for_week
    try:
        result = close_week(
            args.week,
            Path(args.data_dir) if args.data_dir else DEFAULT_DATA_DIR,
            date.fromisoformat(args.today) if args.today else None,
            integration_runner=runner,
        )
    except WeekCloseError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        for kind in CLOSE_KINDS:
            r = result[kind]
            print(f"{args.week} {kind}: {r['shard_files']} shard(s), {r['lines_in']} line(s) in, "
                  f"{r['lines_out']} out, {r['duplicates_dropped']} exact duplicate(s) dropped")
        for line in result.get("store_export", []):
            print(f"{args.week} {line}")
        sw = result["main_checkout_tools"]
        print(f"{args.week} main-checkout tools rows: swept {sw['swept']} ({sw['duplicates_dropped']} duplicate(s) dropped)"
              + (f"; {sw['skipped']}" if sw["skipped"] else ""))
        for kind, ao in result["main_checkout_append_only"].items():
            print(f"{args.week} main-checkout {kind} rows: swept {ao['swept']} ({ao['duplicates_dropped']} duplicate(s) dropped)"
                  + (f"; {ao['skipped']}" if ao["skipped"] else ""))
        rd = result["durations"]
        print(f"{args.week} hand-closure durations: re-derived {rd['rederived']} unknown, dropped {rd['stale_dropped']} stale unknown row(s)"
              + (f"; {rd['skipped']}" if rd["skipped"] else ""))
        wl = result["working_log"]
        print(f"{args.week} working_log: folded {wl['shard_files']} shard file(s) ({wl['consolidated_rows']} row(s)"
              + (f", {wl['voided_rows']} voided, recorded in working_log_voids.jsonl" if wl.get("voided_rows") else "") + ")")
        if "integration" in result:
            ig = result["integration"]
            print(f"{args.week} closure integration: appended {ig['appended']} row(s), {ig['already']} already recorded, "
                  f"{ig['pending']} not yet merged or read" + (f"; {ig['error']}" if ig["error"] else ""))
        if not args.data_dir:
            print("\n".join(doc_drift_summary()))
    # the rest of the close is done either way; rows left in the store must not read as a clean close
    return 1 if result.get("store_export_failed") else 0


if __name__ == "__main__":
    sys.exit(main())
