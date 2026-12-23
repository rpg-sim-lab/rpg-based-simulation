"""Report-only: which finished ISO weeks still hold per-batch monitoring shards
(TCK-20261001-MONITORING-WEEK-CLOSE-COMMAND). Never blocks; used by `retro_nudge_hook.py` and runnable
on its own (`python3 tools/agent-monitoring/week_close_nudge.py`)."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from monitoring_shard_paths import per_identifier_shard_paths, unexported_rows  # noqa: E402
from monitoring_store import is_store_export  # noqa: E402
from week_close import APPEND_ONLY_KINDS, WeekCloseError, is_finished  # noqa: E402
_REPO_ROOT_STR = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT_STR not in sys.path:
    sys.path.append(_REPO_ROOT_STR)
from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

_KINDS = ("runs", "events", "tools", "working_log", *APPEND_ONLY_KINDS)


def weeks_needing_close(data_root: Path, today: date | None = None) -> list[tuple[str, int]]:
    """[(week, shard_file_count)] for every finished week under `data_root` that still has shard
    files, oldest first. The current and any unfinished week are never listed."""
    today = today or date.today()
    if not Path(data_root).is_dir():
        return []
    out = []
    for week_dir in sorted(p for p in Path(data_root).iterdir() if p.is_dir()):
        try:
            if not is_finished(week_dir.name, today):
                continue
        except WeekCloseError:
            continue  # not an ISO-week directory
        n = sum(not is_store_export(p) for k in _KINDS for p in per_identifier_shard_paths(week_dir, k))
        if n:
            out.append((week_dir.name, n))
    return out


def nudge_message(pending: list[tuple[str, int]]) -> str | None:
    if not pending:
        return None
    listing = ", ".join(f"{w} ({n} shard file(s))" for w, n in pending)
    return (
        f"agent-monitoring-close-week: finished week(s) still hold per-batch shards: {listing}. "
        "Report only: when you decide, run `make agent-monitoring-close-week WEEK=<YYYY-Www>` "
        "(one session per week, committed by the implementer)."
    )


def weeks_needing_export(data_root: Path, today: date | None = None) -> list[tuple[str, int]]:
    """[(week, row_count)] for every finished week with rows in this host's store that no export holds yet. A host
    that did not run the close is told nowhere else."""
    today = today or date.today()

    def finished(week: str) -> bool:
        try:
            return is_finished(week, today)
        except WeekCloseError:
            return False  # not an ISO-week directory

    return unexported_rows(Path(data_root), finished)


def close_nudge(data_root: Path, today: date | None = None) -> str | None:
    """Both report-only lines (shards to fold, store rows to export), or None."""
    lines = [nudge_message(weeks_needing_close(data_root, today))]
    pending = weeks_needing_export(data_root, today)
    if pending:
        listing = ", ".join(f"{week} ({rows} row(s))" for week, rows in pending)
        lines.append(f"agent-monitoring-store: this host's store holds rows of finished week(s) that git does not: {listing}. "
                     "Report only: `python3 tools/agent-monitoring/monitoring_store_export.py --week <YYYY-Www>`, then commit.")
    return "\n".join(line for line in lines if line) or None


if __name__ == "__main__":
    msg = close_nudge(AGENT_MONITORING / "data")
    print(msg or "No finished week has shards.")
