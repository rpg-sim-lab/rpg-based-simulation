"""Goal-variety and cognition metrics of a saved replay (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE).

The real-chunk fixture is A1's ``replay_chunk_flw_s42`` (a real cut; no record in it is hand-written). That chunk holds no directive and
no case for several lifecycle rules, so those are tested on small replays the tests write in tmp_path; each is marked SYNTHETIC. Expected values are
computed by a few independent lines here, not by the tool.
"""

from __future__ import annotations

import ast
import gzip
import json
import statistics
from collections import Counter
from pathlib import Path

from tools.rpg_measure import cognition_metrics as cm

FIX = Path(__file__).parent / "fixtures" / "replay_chunk_flw_s42"
STATE = FIX / "state.canonical.json.gz"


def _state():
    return json.load(gzip.open(STATE, "rt", encoding="utf-8"))


def _synthetic(tmp_path: Path, updates: list[tuple[int, dict]], name: str = "synth") -> Path:
    """SYNTHETIC replay: one chunk, one REFINED_UPDATE per (tick, entity_updates)."""
    d = tmp_path / name
    d.mkdir()
    recs = [{"event_type": "REFINED_UPDATE", "tick": t, "payload": {"update": {"entity_updates": eu}}} for t, eu in updates]
    (d / "chunk_0000.json").write_text(json.dumps(recs))
    return d


def _holds(kind, pid=None):
    """A strategic update that adds project ``pid`` of ``kind`` and makes it current. ``kind=""`` clears the current project."""
    if kind == "":
        return {"strategic": {"current_project_id_set": ""}}
    pid = pid or f"p-{kind}"
    return {"strategic": {"projects_add_or_update": [{"id": pid, "kind": kind}], "current_project_id_set": pid}}


def _move(kind, target):
    return {"navigation": {"target_set": target, "target_purpose_set": {"project_kind": kind} if kind is not None else None}}


NOTHING = {"strategic": {"current_project_id_set": None}, "navigation": {"target_set": None, "target_purpose_set": None}}


def _records():
    return [r for r in json.load(open(FIX / "chunk_0000.json")) if r["event_type"] == "REFINED_UPDATE"]


def test_fixture_goal_time_matches_an_independent_read():
    recs = _records()
    last = recs[-1]["tick"]
    expected: Counter = Counter()
    for sid in {s for r in recs for s in r["payload"]["update"]["entity_updates"]}:
        mine = [(r["tick"], r["payload"]["update"]["entity_updates"][sid]) for r in recs if sid in r["payload"]["update"]["entity_updates"]]
        cur, cursor, projects = cm.NOT_SEEN, mine[0][0], {}
        for t, u in mine:
            strat = u.get("strategic") or {}
            projects.update({p["id"]: p["kind"] for p in strat.get("projects_add_or_update") or []})
            pid = strat.get("current_project_id_set")
            if pid is None:
                continue
            expected[cur] += t - cursor
            cur, cursor = (projects.get(pid, cm.UNKNOWN_KIND) if pid else cm.NO_GOAL), t
        expected[cur] += last - cursor
    m = cm.compute(FIX, _state())
    total = sum(expected.values())
    assert m["replay"]["body_ticks"] == total
    for kind, n in expected.items():
        if n:
            assert m["goal_time_share"][kind] == round(n / total, 4)
    assert abs(sum(m["goal_time_share"].values()) - 1) < 0.001
    assert abs(sum(m["movement_purpose_share"].values()) - 1) < 0.001


def test_a_null_field_in_the_real_chunk_ends_no_interval(tmp_path):
    """The replay writes every optional field, so null means unchanged. Removing the nulls from the real chunk must change nothing."""
    recs = json.load(open(FIX / "chunk_0000.json"))
    removed: Counter = Counter()
    for r in recs:
        if r["event_type"] != "REFINED_UPDATE":
            continue
        for u in r["payload"]["update"]["entity_updates"].values():
            for part, key in (("navigation", "target_purpose_set"), ("strategic", "current_project_id_set")):
                if u.get(part) and key in u[part] and u[part][key] is None:
                    del u[part][key]
                    removed[key] += 1
    assert removed["target_purpose_set"] and removed["current_project_id_set"]  # the real chunk does carry both nulls
    d = tmp_path / "stripped"
    d.mkdir()
    (d / "chunk_0000.json").write_text(json.dumps(recs))
    got, want = cm.compute(d), cm.compute(FIX)
    for key in ("goal_time_share", "movement_purpose_share", "class_share"):
        assert got[key] == want[key]


def test_a_goal_lasts_to_the_next_goal_a_clear_ends_it_and_death_closes_the_span(tmp_path):  # SYNTHETIC
    d = _synthetic(tmp_path, [(10, {"1": _holds("stabilize")}), (15, {"1": NOTHING}), (20, {"1": _holds("harvesting")}), (30, {"1": _holds("")}),
                          (40, {"1": {"combat": {"alive_set": False}}}), (50, {"2": {}})])
    m = cm.compute(d, classes={"project:stabilize": "regional danger", "project:harvesting": "work"})
    # body 1 spans 10..40 (death): stabilize 10, harvesting 10, no current project 10; body 2 spans 50..50: nothing
    assert m["replay"]["body_ticks"] == 30 and m["replay"]["deaths"] == 1
    assert m["goal_time_share"] == {cm.NO_GOAL: 0.3333, "harvesting": 0.3333, "stabilize": 0.3333}


def test_movement_purpose_is_a_separate_view_and_a_target_clear_touches_no_goal(tmp_path):  # SYNTHETIC
    d = _synthetic(tmp_path, [(0, {"1": _holds("stabilize")}), (10, {"1": _move("none", [1, 1])}), (20, {"1": NOTHING}),
                          (30, {"1": {"navigation": {"target_clear": True}}}), (40, {"1": {}})])
    m = cm.compute(d, classes={"project:stabilize": "regional danger"})
    assert m["goal_time_share"] == {"stabilize": 1.0}
    assert m["movement_purpose_share"] == {"none": 0.5, cm.NO_PURPOSE: 0.25, cm.TARGET_CLEARED: 0.25}


def test_classes_come_from_data_combat_is_not_survival_and_unknown_kinds_are_unclassified(tmp_path):  # SYNTHETIC
    classes = cm.load_classes()
    assert cm.classify("combat", classes) == "conflict" and cm.classify("harvesting", classes) == "work" and cm.classify("stabilize", classes) == "regional danger"
    assert cm.classify("resolve_blocker", classes) == "unblocking" and cm.classify("combat_retreat", classes) == "survival" and cm.classify("town_return", classes) == "town_return (mixed)"
    assert cm.classify("social", classes) == "social" and cm.classify("training", classes) == "ambition" and cm.classify("preparation", classes) == "work" and cm.classify("exploration", classes) == "roaming"
    assert "fighting" not in " ".join(classes)
    d = _synthetic(tmp_path, [(0, {"1": _holds("brand_new_goal")}), (10, {"1": {}})])
    m = cm.compute(d)
    assert m["class_share"] == {cm.UNCLASSIFIED: 1.0} and m["unclassified_kinds"] == ["brand_new_goal"]
    assert "| ambition | 0.0% |" in cm.render_md(m, "x")


def test_variety_counts_distinct_goal_kinds_per_body(tmp_path):  # SYNTHETIC
    d = _synthetic(tmp_path, [(0, {"1": _holds("a"), "2": _holds("a"), "3": {}}), (5, {"1": _holds("b"), "2": _holds("a")}), (9, {"1": {}})])
    m = cm.compute(d, classes={})
    assert m["distinct_goal_kinds_per_body"] == {"0": 1, "1": 1, "2": 1}
    assert m["bodies_with_one_goal_kind"] == 1 and m["bodies_with_no_goal_kind"] == 1


def test_directives_are_counted_as_unique_ids_and_as_records(tmp_path):  # SYNTHETIC
    dirs = lambda *ids: {"strategic": {"directives_add_or_update": [{"id": i, "kind": "group_objective"} for i in ids]}}  # noqa: E731
    d = _synthetic(tmp_path, [(1, {"1": dirs("x", "y")}), (2, {"1": dirs("x")}), (3, {"2": {"strategic": {"directives_add_or_update": [{"id": "z", "kind": "avenge"}]}}})])
    m = cm.compute(d, classes={})
    assert m["directives"] == {"group_objective": {"unique_ids": 2, "records": 3}, "avenge": {"unique_ids": 1, "records": 1}}


def test_beliefs_and_facts_come_from_the_end_state_and_say_so_without_one():
    state = _state()
    alive = {i: e for i, e in state["entities"].items() if e["combat"]["alive"] and e["lifecycle"]["active"]}
    beliefs = [len(e["strategic"]["beliefs"]) for e in alive.values()]
    m = cm.compute(FIX, state)
    assert m["state"]["beliefs_per_body"]["bodies"] == len(alive)
    assert m["state"]["beliefs_per_body"]["max"] == max(beliefs)
    assert m["state"]["beliefs_per_body"]["zero"] == sum(1 for b in beliefs if not b)
    assert cm.compute(FIX)["state"] == "not available (no --state)" and cm.compute(FIX)["by_kind"] == "not available (no --state)"


def test_within_kind_spread_is_the_coefficient_of_variation_of_each_key():  # SYNTHETIC
    ent = lambda s, x: {"kind": "wolf", "combat": {"alive": True}, "lifecycle": {"active": True}, "attributes": {"strength": x},  # noqa: E731
                        "aptitude": {"str_apt": 1.0}, "identity": {"personality": {"bravery": 0.5}}, "strategic": {"beliefs": {}}, "self_model": {"knowledge": {"facts": {}}}}
    state = {"entities": {"1": ent(1, 10), "2": ent(2, 20), "3": ent(3, 30)}}
    row = cm.state_metrics(state)["within_kind_spread"]["wolf"]
    assert row["median_cv_attributes"] == round(statistics.pstdev([10, 20, 30]) / 20, 4)
    assert row["median_cv_aptitudes"] == 0.0 and row["median_cv_personality"] == 0.0


def test_output_is_byte_stable_and_has_no_absolute_paths(tmp_path):
    outs = []
    for name in ("a", "b"):
        assert cm.main(["--replay", str(FIX), "--state", str(STATE), "--out", str(tmp_path / name), "--label", "fixture"]) == 0
        outs.append(tmp_path / name)
    for p in sorted(outs[0].iterdir()):
        assert p.read_bytes() == (outs[1] / p.name).read_bytes()
        assert str(tmp_path) not in p.read_text() and str(FIX) not in p.read_text() and "/mnt/" not in p.read_text()
    assert sorted(p.name for p in outs[0].iterdir()) == ["cognition_metrics.json", "cognition_metrics.md"]


def test_a_bad_replay_exits_2_with_a_message(tmp_path, capsys):
    assert cm.main(["--replay", str(tmp_path / "nope"), "--out", str(tmp_path / "o")]) == 2
    assert "not found" in capsys.readouterr().err


def test_the_tool_imports_nothing_from_src():
    tree = ast.parse(Path(cm.__file__).read_text())
    for node in ast.walk(tree):
        mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        assert all(m.split(".")[0] != "src" for m in mods)


def test_a_tick_is_counted_once_and_a_name_in_both_spaces_gets_one_class(tmp_path):  # SYNTHETIC
    """A replay tick holds ONE value (the active project's kind). 'training' is looked up as project:training (ambition); a goal-only name such as
    z_adventure_route is roaming; 'harvesting' exists as goal and project and both are work, so the tick is counted in exactly one class."""
    d = _synthetic(tmp_path, [(0, {"1": _holds("z_adventure_route")}), (10, {"1": _holds("training")}), (20, {"1": _holds("harvesting")}), (30, {"1": {}})])
    m = cm.compute(d)
    assert m["class_share"] == {"roaming": 0.3333, "ambition": 0.3333, "work": 0.3333}
    assert abs(sum(m["class_share"].values()) - 1) < 0.001 and m["unclassified_kinds"] == []


def test_an_objective_kind_held_as_a_project_is_social_party_follow(tmp_path):  # SYNTHETIC
    """Party sync makes a follower hold its leader's objective kind as its project kind. A string that is also a project or goal kind keeps that class."""
    classes, party = cm.load_classes(), cm.load_party_follow()
    assert len(party) == 14 and all(cm.classify(k, classes) == "social" for k in party)
    assert not party & {key.split(":", 1)[1] for key in classes}  # no ObjectiveKind string is also a classed project or goal kind today
    assert cm.classify("harvesting", {"goal:harvesting": "work"}, {"harvesting"}) == "work"
    d = _synthetic(tmp_path, [(0, {"1": _holds("investigate")}), (10, {"1": _holds("social")}), (20, {"1": {}})])
    m = cm.compute(d)
    assert m["class_share"] == {"social": 1.0} and m["party_follow_share"] == {"investigate": 0.5} and m["unclassified_kinds"] == []
    md = cm.render_md(m, "x")
    assert "| social: party follow (part of the row above) | 50.0% | investigate |" in md
    for cls in set(classes.values()):
        assert f"| {cls} | " in md


def test_projects_created_versus_ever_current_matches_an_independent_read():
    created: dict = {}
    current: set = set()
    for r in _records():
        for sid, u in r["payload"]["update"]["entity_updates"].items():
            strat = u.get("strategic") or {}
            for p in strat.get("projects_add_or_update") or []:
                created[(sid, p["id"])] = p["kind"]
            if strat.get("current_project_id_set"):
                current.add((sid, strat["current_project_id_set"]))
    assert created  # the real chunk does write projects
    got = cm.compute(FIX)["project_use"]
    assert {k: v["created"] for k, v in got.items()} == Counter(created.values())
    for kind, row in got.items():
        used = sum(1 for key, k in created.items() if k == kind and key in current)
        assert row["ever_current"] == used and row["never_current_share"] == round(1 - used / row["created"], 4)


def test_a_project_that_is_never_current_shows_as_such(tmp_path):  # SYNTHETIC
    quest = {"strategic": {"projects_add_or_update": [{"id": "q1", "kind": "quest"}], "current_project_id_set": None}}
    d = _synthetic(tmp_path, [(0, {"1": _holds("guild")}), (5, {"1": quest}), (9, {"1": quest})])
    m = cm.compute(d)
    assert m["project_use"]["quest"] == {"created": 1, "ever_current": 0, "never_current_share": 1.0}
    assert m["project_use"]["guild"] == {"created": 1, "ever_current": 1, "never_current_share": 0.0}
    assert "| quest | 1 | 0 | 100.0% |" in cm.render_md(m, "x")


def test_reflex_firings_are_counted_by_id_and_are_not_measured_without_a_trace(tmp_path):  # SYNTHETIC
    trace = tmp_path / "reflex_trace.jsonl"
    trace.write_text("".join(json.dumps({"reflex": name}) + "\n" for name in ("flee", "eat", "flee")), encoding="utf-8")
    assert cm.reflex_counts(trace) == {"records": 3, "by_reflex": {"flee": 2, "eat": 1}, "records_dropped": "unknown", "share": cm.REFLEX_NO_SHARE}
    (tmp_path / "reflex_trace_summary.json").write_text(json.dumps({"records_dropped": 2}), encoding="utf-8")
    assert cm.reflex_counts(trace)["records_dropped"] == 2
    measured = cm.compute(FIX, reflex_trace=trace)
    assert measured["reflexes"]["records"] == 3 and "| flee | 2 |" in cm.render_md(measured, "x")
    unmeasured = cm.compute(FIX)
    assert unmeasured["reflexes"] == cm.REFLEX_NOT_MEASURED and cm.REFLEX_NOT_MEASURED in cm.render_md(unmeasured, "x")


def test_an_unreadable_reflex_trace_exits_2(tmp_path, capsys):
    bad = tmp_path / "reflex_trace.jsonl"
    bad.write_text("not json\n", encoding="utf-8")
    assert cm.main(["--replay", str(FIX), "--out", str(tmp_path / "out"), "--reflex-trace", str(bad)]) == 2
    assert "unreadable reflex trace" in capsys.readouterr().err


def test_a_traced_run_where_nothing_fired_is_a_measured_zero_and_a_missing_trace_is_not(tmp_path):
    trace = tmp_path / "reflex_trace.jsonl"  # never created: the writer opens it on the first record
    summary = tmp_path / "reflex_trace_summary.json"
    summary.write_text(json.dumps({"records_written": 0, "records_dropped": 0}), encoding="utf-8")
    assert cm.reflex_counts(trace) == {"records": 0, "by_reflex": {}, "records_dropped": 0, "share": cm.REFLEX_NO_SHARE}
    assert cm.main(["--replay", str(FIX), "--out", str(tmp_path / "out"), "--reflex-trace", str(trace)]) == 0
    summary.write_text(json.dumps({"records_written": 4, "records_dropped": 0}), encoding="utf-8")
    assert cm.main(["--replay", str(FIX), "--out", str(tmp_path / "out2"), "--reflex-trace", str(trace)]) == 2  # records were written and the file is gone
