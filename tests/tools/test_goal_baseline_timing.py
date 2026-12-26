"""Arithmetic and guards of the goal-baseline timing tools (TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS). Nothing from ``src``."""

from __future__ import annotations

import pytest

from tools.rpg_measure import goal_baseline_run as run_tool
from tools.rpg_measure import goal_baseline_timing as timing


def _rows(moment, side, *seconds, label="town"):
    return [{"moment": moment, "side": side, "seconds": s, "label": label, "tick": 7, "bodies_goal_pass": 2} for s in seconds]


def test_summary_takes_the_median_per_moment_then_sums():
    rows = _rows("a", "base", 1.0, 2.0, 9.0) + _rows("a", "new", 3.0, 4.0, 5.0) + _rows("b", "base", 1.0, 1.0, 1.0, label="fight") + _rows("b", "new", 1.0, 1.0, 8.0, label="fight")
    entries = timing.summarise_rows(rows)
    assert [(e["base"], e["new"]) for e in entries] == [(2.0, 4.0), (1.0, 1.0)]
    text = timing.render_summary(entries)
    assert "summed ratio is 1.67, within 2" in text
    assert "| fight | 1 |" in text


def test_summary_refuses_unequal_repeats():
    with pytest.raises(ValueError):
        timing.summarise_rows(_rows("a", "base", 1.0, 2.0) + _rows("a", "new", 1.0))


def test_trees_alternate_which_goes_first():
    assert [side for side, _ in timing.tree_order(0, "b", "n")] == ["base", "new"]
    assert [side for side, _ in timing.tree_order(1, "b", "n")] == ["new", "base"]


def test_labels_read_fight_before_town_before_open():
    tiles = {(0, 0), (1, 0)}
    assert timing.moment_label([(0.0, 0.0), (1.0, 0.0)], lambda i, j, d: True, tiles) == "fight"
    assert timing.moment_label([(0.0, 0.0), (1.0, 0.0)], lambda i, j, d: False, tiles) == "town"
    assert timing.moment_label([(9.0, 9.0), (20.0, 20.0)], lambda i, j, d: True, tiles) == "open"


def test_a_moment_is_unpickled_only_from_the_given_own_folder(tmp_path):
    own = timing._common().own_moment
    (tmp_path / "run").mkdir()
    inside = tmp_path / "run" / "m.ckpt"
    inside.write_bytes(b"x")
    outside = tmp_path / "m.ckpt"
    outside.write_bytes(b"x")
    link = tmp_path / "run" / "link.ckpt"
    link.symlink_to(outside)
    assert own(str(inside), str(tmp_path / "run")) == inside.resolve()
    for path in (outside, link):
        with pytest.raises(SystemExit):
            own(str(path), str(tmp_path / "run"))


def test_moment_ticks_are_a_fixed_draw():
    ticks = run_tool.draw_moment_ticks()
    assert ticks == run_tool.draw_moment_ticks()
    assert len(set(ticks)) == 30 and ticks == sorted(ticks) and 0 <= ticks[0] and ticks[-1] < 7200
