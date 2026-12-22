"""The `refusal` rows of manual_actions.py (TCK-20261222-PERMISSION-REFUSAL-WEEK-MEASURE)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "agent-monitoring"))
import manual_actions as ma  # noqa: E402

ASKED = "2026-12-22T01:52:04Z"


def _record(tmp_path: Path, **kw: str) -> dict:
    return ma.record_refusal("s-u24", "u24", "live_install", ASKED, data_dir=tmp_path, **kw)


def test_a_row_carries_every_field_and_the_lag_and_wait(tmp_path: Path) -> None:
    """A refusal row holds every field, with lag and wait in minutes."""
    row = _record(tmp_path, reported_at="2026-12-22T01:55:04Z", approved_at="2026-12-22T02:02:29Z", note="n")
    assert row["category"] == "permission_refusal" and row["source"] == "refusal" and row["kind"] == "refused"
    assert (row["report_lag_min"], row["wait_min"]) == (3.0, 10.4)


def test_a_closing_row_pairs_with_the_first_and_nothing_is_edited(tmp_path: Path) -> None:
    """A second row closes the first; the first line stays."""
    _record(tmp_path)
    _record(tmp_path, approved_at="2026-12-22T02:02:29Z")
    lines = next(tmp_path.glob("*/*.manual_actions.jsonl")).read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    [merged] = ma.load_refusals(tmp_path)
    assert merged["wait_min"] == 10.4


def test_the_summary_totals_refused_and_owner_wait_separately_and_lists_open_rows(tmp_path: Path) -> None:
    """Refused and owner_wait totals are separate and open rows are listed."""
    _record(tmp_path, approved_at="2026-12-22T02:02:04Z")
    ma.record_refusal("p-ubuntu", "ubuntu", "push", "2026-12-22T02:21:00Z", kind="owner_wait", data_dir=tmp_path)
    ma.record_refusal("old", "u24", "push", "2026-12-01T00:00:00Z", data_dir=tmp_path)
    text = ma.refusal_summary(ma.load_refusals(tmp_path), "2026-12-22")
    assert "## refused: 1 row(s)" in text and "live_install: 1, wait total 10.0 min, median 10.0 min" in text
    assert "## owner_wait: 1 row(s)" in text and "p-ubuntu (ubuntu) push asked 2026-12-22T02:21:00Z" in text


def test_an_owner_wait_closed_without_a_kind_stays_an_owner_wait(tmp_path: Path) -> None:
    """The first row's kind stands, so the wait is summed under owner_wait."""
    ma.record_refusal("p", "ubuntu", "push", ASKED, kind="owner_wait", data_dir=tmp_path)
    ma.record_refusal("p", "ubuntu", "push", ASKED, approved_at="2026-12-22T02:02:04Z", data_dir=tmp_path)
    text = ma.refusal_summary(ma.load_refusals(tmp_path), "2026-12-22")
    assert "## refused: 0 row(s)" in text and "## owner_wait: 1 row(s)" in text
    assert "push: 1, wait total 10.0 min" in text


def test_refusal_rows_are_not_counted_by_the_session_layer_metric(tmp_path: Path) -> None:
    """The session-layer counts ignore refusal rows."""
    row = _record(tmp_path)
    tally = {"category": "manual_wake", "source": "tally", "count": 2}
    assert ma.count_by_category([row, tally]) == ma.count_by_category([tally])


@pytest.mark.parametrize("kwargs", [{"type_": "reboot"}, {"kind": "maybe"}, {"refused_at": "soon"}, {"approved_at": "2026-12-22T01:00:00Z"}])
def test_a_bad_type_kind_or_time_is_refused_and_nothing_is_written(tmp_path: Path, kwargs: dict) -> None:
    """Bad input raises and writes nothing."""
    args = {"type_": "push", "refused_at": ASKED, **kwargs}
    with pytest.raises(ValueError):
        ma.record_refusal("s", "u24", args.pop("type_"), args.pop("refused_at"), data_dir=tmp_path, **args)
    assert not list(tmp_path.glob("*/*.jsonl"))
