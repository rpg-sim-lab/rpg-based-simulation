"""Tests for tools/agent-monitoring/context_pilot_report.py (TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT).

Every transcript here is synthetic and built in the test; no real transcript is read.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_MONITORING_TOOLS_DIR = _REPO_ROOT / "tools" / "agent-monitoring"
if str(_MONITORING_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_MONITORING_TOOLS_DIR))
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import context_pilot_report as cpr  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

SENTINEL = "zzsentinelzz"
NOTE = "/repo/.claude/handover/testing-planner.md"
SINCE = cpr.parse_time("2026-12-22T00:00:00Z")
UNTIL = cpr.parse_time("2026-12-23T00:00:00Z")


def _at(minute: float) -> str:
    return cpr.iso(SINCE + 36_000 + minute * 60)


def _usage(context: int, hour: int = 0, five: int = 0, output: int = 0) -> dict:
    usage = {"input_tokens": 0, "cache_creation_input_tokens": hour + five,
             "cache_read_input_tokens": context - hour - five, "output_tokens": output}
    if hour or five:
        usage["cache_creation"] = {"ephemeral_1h_input_tokens": hour, "ephemeral_5m_input_tokens": five}
    return usage


def _request(rid: str, minute: float, context: int, tool: tuple[str, dict] | None = None, **usage) -> dict:
    content = [{"type": "text", "text": SENTINEL}]
    if tool:
        content.append({"type": "tool_use", "name": tool[0], "input": tool[1]})
    return {"type": "assistant", "requestId": rid, "timestamp": _at(minute),
            "message": {"id": rid, "usage": _usage(context, **usage), "content": content}}


def _boundary(minute: float, pre_tokens: int, trigger: str = "auto") -> list[dict]:
    return [{"type": "system", "subtype": "compact_boundary", "timestamp": _at(minute),
             "compactMetadata": {"trigger": trigger, "preTokens": pre_tokens}},
            {"type": "user", "isCompactSummary": True, "timestamp": _at(minute),
             "message": {"content": SENTINEL + "x" * (400 - len(SENTINEL))}}]


def _write(folder: Path, name: str, seat: str, rows: list[dict]) -> Path:
    path = folder / "-mnt-data-Working-rpg-based-simulation" / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    every = [{"type": "agent-name", "agentName": seat}, *rows]
    path.write_text("".join(json.dumps(r) + "\n" for r in every), encoding="utf-8")
    return path


def _report(paths: list[Path], runs: list[dict] | None = None, precompact: list[dict] | None = None) -> dict:
    return cpr.build_report([cpr.read_session(p) for p in paths], SINCE, UNTIL, runs or [], precompact or [],
                            cpr.PILOT_SEATS, cpr.CONTEXT_SEATS)


def test_ite_uses_the_cache_split_and_falls_back_without_it():
    split = cpr.request_from_usage(0, _usage(1000, hour=100, five=40, output=10))
    assert split.ite == 2 * 100 + 1.25 * 40 + 0.1 * 860 + 5 * 10
    assert split.context == 1000
    bare = cpr.request_from_usage(0, {"cache_creation_input_tokens": 100, "input_tokens": 7})
    assert bare.ite == 7 + 1.25 * 100
    assert bare.cache_type == "unknown"


def test_one_row_per_request_and_skips_sidechain_and_empty(tmp_path):
    side = dict(_request("s", 1, 500), isSidechain=True)
    path = _write(tmp_path, "a", "testing-planner",
                  [_request("r1", 0, 100), _request("r1", 0, 100), side, _request("z", 2, 0)])
    assert len(cpr.read_session(path).requests) == 1


def test_compaction_split_crossing_and_after_side(tmp_path):
    rows = [_request("a", 0, 200_000), _request("b", 1, 260_000, hour=1000), *_boundary(2, 270_000),
            _request("c", 3, 50_000, tool=("Read", {"file_path": NOTE})),
            _request("d", 4, 60_000, tool=("Bash", {"command": "sed -n 1,9p agent-working/lead/rules_in_force.md"})),
            _request("e", 5, 70_000),
            _request("f", 60, 255_000), *_boundary(105, 256_000), _request("g", 106, 40_000),
            _request("h", 107, 90_000), *_boundary(108, 100_000)]
    report = _report([_write(tmp_path, "a", "testing-planner", rows)])
    first, idle, never = report["pilot"]
    sizes = {r.context: r.ite for r in cpr.read_session(tmp_path.glob("*/a.jsonl").__next__()).boundaries[0].after}
    assert first["kind"] == "window" and first["compared"]
    assert first["before_ite"] == round(cpr.request_from_usage(0, _usage(260_000, hour=1000)).ite)
    assert first["after_ite"] == round(sizes[50_000] + sizes[60_000])
    assert first["after_upper_ite"] == round(sum(sizes.values()))
    assert idle["kind"] == "idle" and not idle["compared"]  # exactly 45 minutes after the last row
    assert never["before_ite"] == 0 and never["compared"]
    assert report["totals"]["compared"] == 2 and report["totals"]["never_crossed"] == 1


def test_window_compaction_under_250k_is_compared_and_a_manual_one_is_not(tmp_path):
    rows = [_request("a", 0, 247_000), *_boundary(1, 247_000), _request("b", 2, 40_000),
            _request("c", 3, 260_000), *_boundary(4, 270_000, trigger="manual")]
    report = _report([_write(tmp_path, "a", "testing-planner", rows)])
    under, manual = report["pilot"]
    assert under["compared"] and not under["crossed"] and under["before_ite"] == 0
    assert not manual["compared"]
    assert report["totals"]["compared"] == 1
    assert "of which 1 never crossed 250k" in cpr.render(report)


def test_after_side_counts_one_request_when_nothing_reads_the_note(tmp_path):
    rows = [*_boundary(1, 100), _request("a", 2, 1000), _request("b", 3, 2000)]
    boundary = cpr.read_session(_write(tmp_path, "a", "testing-planner", rows)).boundaries[0]
    assert cpr.after_ite(boundary.after) == (boundary.after[0].ite, sum(r.ite for r in boundary.after))


@pytest.mark.parametrize("command,reads", [
    (f"cat {NOTE}", True),
    (f"cd /x && head -40 {NOTE}", True),
    ("sed -n 1,9p agent-working/lead/rules_in_force.md", True),
    ("cat agent-working/lead/rules_in_force_game.md", True),
    (f"cat <<'EOF' > {NOTE}\ntext\nEOF", False),
    (f"sed -i s/a/b/ {NOTE}", False),
    (f"echo done >> {NOTE}", False),
    (f"cat other.md > {NOTE}", False),
])
def test_bash_read_of_the_note_is_not_a_write(command, reads):
    assert cpr.bash_reads_note(command) is reads


@pytest.mark.parametrize("usage,gap_min,case", [
    ({"hour": 10}, 54.5, "warm"), ({"hour": 10}, 61, "cold"),
    ({"five": 10}, 4, "warm"), ({"five": 10}, 6, "cold"), ({}, 1, "unknown"),
])
def test_compaction_call_cache_case(usage, gap_min, case):
    last = cpr.request_from_usage(0, _usage(1000, **usage))
    boundary = cpr.Boundary(0, "auto", 100_000, gap_min * 60, summary_chars=400, before=[last])
    low, high = cpr.call_estimate(boundary)
    assert cpr.cache_case(boundary) == case
    assert (low, high) == {"warm": (10_500, 10_500), "cold": (200_500, 200_500), "unknown": (10_500, 200_500)}[case]


def test_window_seat_match_run_record_and_tenth_compaction(tmp_path):
    early = [{"type": "system", "subtype": "compact_boundary", "timestamp": "2026-12-21T10:00:00Z"}]
    rows = [*early, *[r for i in range(11) for r in _boundary(i, 100)]]
    paths = [_write(tmp_path, "a", "testing-implementer", rows),
             _write(tmp_path, "b", "testing-implementer-2", _boundary(1, 100)),
             _write(tmp_path, "c", "testing-designer", _boundary(1, 100))]
    runs = [{"session_id": "a", "ticket_id": "TCK-X", "start_ts": _at(-1), "end_ts": _at(0.5)}]
    report = _report(paths, runs=runs)
    assert report["per_seat"] == {"testing-planner": 0, "testing-implementer": 10}
    assert report["window"]["closed_by_count_at"] == _at(9)
    assert [r["seat"] for r in report["context_seats"]] == ["testing-implementer-2"]
    assert report["pilot"][0]["mid_ticket"] == ["TCK-X"]
    assert report["pilot"][1]["mid_ticket"] == []
    assert f"closed at compaction 10: {_at(9)}" in cpr.render(report)


def test_monitoring_rows_are_read_once_across_worktrees(tmp_path):
    row = json.dumps({"ts": _at(0), "seat": "testing-planner", "state": "stale", "reasons": ["old"]})
    for root in (tmp_path, tmp_path / ".claude" / "worktrees" / "w"):
        shard = root / AGENT_MONITORING / "data" / "2026-W52" / "b.precompact.jsonl"
        shard.parent.mkdir(parents=True)
        shard.write_text(row + "\nnot json\n", encoding="utf-8")
    rows = cpr.monitoring_rows(tmp_path, "precompact")
    assert len(rows) == 1
    assert _report([], precompact=rows)["precompact"] == [
        {"seat": "testing-planner", "check": "before", "state": "stale", "reasons": "old", "rows": 1}]


def test_the_two_checks_of_one_compaction_are_counted_apart() -> None:
    """One compaction gives one `before` and one `after` count; a row without the field is a `before` row."""
    row = {"ts": _at(0), "seat": "testing-planner", "state": "current", "reasons": []}
    counted = _report([], precompact=[row, {**row, "check": "before"}, {**row, "check": "after"}])
    assert [(r["check"], r["rows"]) for r in counted["precompact"]] == [("after", 1), ("before", 2)]
    assert "testing-planner after current - 1" in cpr.render(counted)


def test_main_prints_no_message_text_and_writes_only_json(tmp_path, capsys):
    transcripts, out = tmp_path / "projects", tmp_path / "out.json"
    path = _write(transcripts, "a", "testing-planner", [_request("a", 0, 300_000), *_boundary(1, 300_000)])
    before = path.read_bytes()
    assert cpr.main(["--since", cpr.iso(SINCE), "--until", cpr.iso(UNTIL), "--transcripts", str(transcripts),
                     "--repo-root", str(tmp_path), "--json", str(out)]) == 0
    assert SENTINEL not in capsys.readouterr().out + out.read_text(encoding="utf-8")
    assert path.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out.json", "projects"]


@pytest.mark.parametrize(("seat", "counted"), [("rpg-implementer-ubuntu", 1), ("testing-planner", 0)])
def test_only_the_pilot_seats_stop_at_the_pilot_end_date(tmp_path, monkeypatch, seat, counted):
    monkeypatch.setattr(cpr, "PILOT_END", cpr.iso(SINCE + 3600))  # the compaction below is after it
    transcripts, out = tmp_path / "projects", tmp_path / "out.json"
    _write(transcripts, "a", seat, [_request("a", 0, 300_000), *_boundary(1, 300_000)])
    seats = [] if seat in cpr.PILOT_SEATS else ["--seats", seat]
    assert cpr.main(["--since", cpr.iso(SINCE), *seats, "--transcripts", str(transcripts),
                     "--repo-root", str(tmp_path), "--json", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["per_seat"][seat] == counted
    assert report["window"]["ended"] is (not counted)
