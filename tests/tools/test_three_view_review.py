"""The three-view review of a saved replay (TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY).

The fixture ``fixtures/replay_chunk_flw_s42`` is cut from a REAL replay chunk (frontier_living_world s42, the equality run's
base arm) by the cut script recorded in its CUT_FROM.txt; no record in it is hand-written. Expected values are read straight
from the fixture JSON by a few lines of this test, independent of the tool.
"""

from __future__ import annotations

import ast
import json
from collections import Counter
from pathlib import Path

import pytest

from tools.rpg_measure import replay_reader as rr
from tools.rpg_measure import run_survey, three_view_review
from tools.rpg_measure.three_view_render import Names

FIX = Path(__file__).parent / "fixtures" / "replay_chunk_flw_s42"
STATE = FIX / "state.canonical.json.gz"
TOOL_FILES = ["replay_reader.py", "run_survey.py", "three_view_render.py", "three_view_review.py"]


def _raw_updates():
    return [(r["tick"], r["payload"]["update"]) for r in json.load(open(FIX / "chunk_0000.json")) if r["event_type"] == "REFINED_UPDATE"]


def _top_ids(n: int = 2):
    return rr.busiest(run_survey.survey(FIX)["per_body"], n)


def test_the_fixture_is_a_real_cut_with_its_provenance():
    note = (FIX / "CUT_FROM.txt").read_text()
    assert note.startswith("real replay chunk_")
    assert _raw_updates()


def test_chunk_paths_are_in_chunk_order_and_bad_input_names_the_problem(tmp_path):
    (tmp_path / "chunk_0010.json").write_text("[]")
    (tmp_path / "chunk_0002.json").write_text("[]")
    assert [p.name for p in rr.chunk_paths(tmp_path)] == ["chunk_0002.json", "chunk_0010.json"]
    with pytest.raises(rr.ReplayError, match="no chunk_"):
        rr.chunk_paths(_empty(tmp_path))
    with pytest.raises(rr.ReplayError, match="not found"):
        rr.chunk_paths(tmp_path / "nope")
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "chunk_0000.json").write_text("{not json")
    with pytest.raises(rr.ReplayError, match="chunk_0000.json"):
        list(rr.iter_records(bad))
    notlist = tmp_path / "notlist"
    notlist.mkdir()
    (notlist / "chunk_0000.json").write_text("{}")
    with pytest.raises(rr.ReplayError, match="not a JSON list"):
        list(rr.iter_records(notlist))


def _empty(tmp_path: Path) -> Path:
    d = tmp_path / "emptydir"
    d.mkdir()
    return d


def test_iter_updates_streams_every_refined_update_in_order():
    got = list(rr.iter_updates(FIX))
    raw = _raw_updates()
    assert [t for t, _ in got] == [t for t, _ in raw]
    assert [t for t, _ in got] == sorted(t for t, _ in got)


def test_survey_counts_match_an_independent_read():
    s = run_survey.survey(FIX)
    raw = _raw_updates()
    per_body = Counter(int(sid) for _, U in raw for sid in U["entity_updates"])
    assert s["per_body"] == per_body
    assert s["update_ticks"] == len(raw)
    goals = Counter(u["navigation"]["target_purpose_set"]["project_kind"] for _, U in raw for u in U["entity_updates"].values()
                    if (u.get("navigation") or {}).get("target_purpose_set", {}) and u["navigation"]["target_purpose_set"].get("project_kind"))
    assert s["goals"] == dict(sorted(goals.items(), key=lambda kv: (-kv[1], kv[0])))


def test_busiest_breaks_ties_by_lower_id():
    assert rr.busiest(Counter({7: 3, 2: 3, 9: 5, 1: 1}), 3) == [9, 2, 7]


def test_collect_lives_gathers_the_same_positions_and_goals_as_an_independent_read():
    ids = _top_ids(3)
    lives, facts = rr.collect_lives(FIX, ids)
    raw = _raw_updates()
    assert facts.updates == len(raw)
    assert sorted(lives) == sorted(ids)
    for i in ids:
        pos = [(t, *U["entity_updates"][str(i)]["new_position"]) for t, U in raw if str(i) in U["entity_updates"] and U["entity_updates"][str(i)].get("new_position")]
        assert lives[i].pos == [tuple(p) for p in pos]
        goals = {t: U["entity_updates"][str(i)]["navigation"]["target_purpose_set"]["project_kind"] for t, U in raw
                 if str(i) in U["entity_updates"] and ((U["entity_updates"][str(i)].get("navigation") or {}).get("target_purpose_set") or {}).get("project_kind")}
        assert lives[i].purpose == goals
        assert len(lives[i].rows) == len(raw)


def test_one_pass_for_many_bodies_gives_each_body_the_same_events_as_a_pass_for_one():
    lives_a, _ = rr.collect_lives(FIX, _top_ids(3))
    lives_b, _ = rr.collect_lives(FIX, [_top_ids(3)[0]])
    first = _top_ids(3)[0]
    assert lives_a[first].events == lives_b[first].events


def _render(tmp_path: Path, name: str = "out", **kw):
    ids = ",".join(str(i) for i in _top_ids(2))
    argv = ["--replay", str(FIX), "--out", str(tmp_path / name), "--bodies", ids, "--label", "fixture"]
    if kw.get("state", True):
        argv += ["--state", str(STATE)]
    if kw.get("trace"):
        argv += ["--decision-trace", str(kw["trace"])]
    assert three_view_review.main(argv) == 0
    return tmp_path / name


def test_the_tool_writes_the_three_views_the_ledger_and_the_survey(tmp_path):
    out = _render(tmp_path)
    ids = _top_ids(2)
    names = sorted(p.name for p in out.iterdir())
    assert names == sorted(["three_lives.html", "survey.html"] + [f"ledger_{i}.html" for i in ids])
    page = (out / "three_lives.html").read_text()
    assert page.count("<svg") >= 1 + len(ids)  # the map plus one timeline per body
    assert "hazard" in page  # region labels come from --state
    ledger = (out / f"ledger_{ids[0]}.html").read_text()
    assert "Goal switches" in ledger and "<circle" in ledger
    lives, _ = rr.collect_lives(FIX, ids)
    for goal in set(lives[ids[0]].purpose.values()):
        assert goal in ledger


def test_output_is_byte_stable_and_has_no_absolute_paths(tmp_path):
    a = _render(tmp_path, "a")
    b = _render(tmp_path, "b")
    for p in sorted(a.iterdir()):
        assert p.read_bytes() == (b / p.name).read_bytes()
        text = p.read_text()
        assert str(tmp_path) not in text and str(FIX) not in text and "/mnt/" not in text


def test_without_state_the_page_says_what_it_dropped(tmp_path):
    out = _render(tmp_path, state=False)
    page = (out / "three_lives.html").read_text()
    assert "No --state" in page and "Not in this page" in page
    assert "hazard" not in page  # no region labels
    assert "No --state" in (out / f"ledger_{_top_ids(2)[0]}.html").read_text()


def test_a_body_without_updates_is_reported_not_crashed(tmp_path):
    argv = ["--replay", str(FIX), "--out", str(tmp_path / "o"), "--bodies", "999999", "--state", str(STATE)]
    assert three_view_review.main(argv) == 0
    assert "Body 999999 has no update in this replay." in (tmp_path / "o" / "three_lives.html").read_text()


def test_the_decision_trace_adds_runners_up_and_its_absence_is_said(tmp_path):
    i = _top_ids(2)[0]
    first_goal_tick = min(rr.collect_lives(FIX, [i])[0][i].purpose)
    trace = tmp_path / "decision_trace.jsonl"
    trace.write_text(json.dumps({"entity_id": i, "tick": first_goal_tick, "routes": [
        {"route_kind": "route_alpha", "score": 0.9, "selected": True}, {"route_kind": "route_beta", "score": 0.4, "selected": False}]}) + "\n")
    with_trace = (_render(tmp_path, "t", trace=trace) / f"ledger_{i}.html").read_text()
    assert "route_alpha 0.90 ✓" in with_trace and "route_beta 0.40" in with_trace
    without = (_render(tmp_path, "n") / f"ledger_{i}.html").read_text()
    assert "no decision_trace.jsonl" in without and "route_alpha" not in without


def test_a_kind_no_source_knows_is_shown_unknown_never_guessed():
    assert Names({}, have_state=False).of(7) == "#7 (kind unknown, no --state)"
    assert Names({}, have_state=True).of(7) == "#7 (kind unknown)"
    assert Names({7: "wolf"}, have_state=True).text("hits {k:7} for 3") == "hits wolf#7 for 3"


def test_auto_picks_the_busiest_bodies(tmp_path):
    out = tmp_path / "auto"
    assert three_view_review.main(["--replay", str(FIX), "--out", str(out), "--auto", "2", "--state", str(STATE)]) == 0
    assert sorted(p.name for p in out.glob("ledger_*.html")) == sorted(f"ledger_{i}.html" for i in _top_ids(2))


def test_a_bad_replay_exits_2_with_a_message(tmp_path, capsys):
    assert three_view_review.main(["--replay", str(tmp_path / "nope"), "--out", str(tmp_path / "o"), "--bodies", "1"]) == 2
    assert "not found" in capsys.readouterr().err


def test_the_tool_imports_nothing_from_src():
    root = Path(rr.__file__).parent
    for name in TOOL_FILES:
        tree = ast.parse((root / name).read_text())
        for node in ast.walk(tree):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            for m in mods:
                assert m.split(".")[0] != "src", f"{name} imports {m}"
