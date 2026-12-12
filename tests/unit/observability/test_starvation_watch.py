"""The starvation watch: its settings and the run ledger's counters behind gate row V9 (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.observability import run_ledger
from src.observability.run_ledger import RunLedger
from src.observability.starvation_watch import WatchSettings, load_watch_settings, parse_watch_settings

K = 3
WATCH = WatchSettings(stuck_ticks=K, meal_min_drop=1.0)


def _entity(eid: int, hunger: float, alive: bool = True, marks=None):
    spatial = SimpleNamespace(swept_cells=dict(marks or {}))
    return SimpleNamespace(id=eid, kind="orc", combat=SimpleNamespace(alive=alive), biological=SimpleNamespace(hunger=hunger), cognition=SimpleNamespace(memory=SimpleNamespace(spatial=spatial)))


def _state(tick: int, *entities):
    return SimpleNamespace(tick=tick, entities={e.id: e for e in entities})


def _result(item):
    """A bool is an accepted/rejected FOOD transfer (a food node); a (source_kind, accepted) pair names the source."""
    source, accepted = item if isinstance(item, tuple) else ("NODE", item)
    return SimpleNamespace(accepted=accepted, source_kind=source)


def _update(results):
    return SimpleNamespace(entity_updates={eid: SimpleNamespace(intent_results=[_result(i) for i in rs]) for eid, rs in results.items()})


@pytest.fixture(autouse=True)
def _ledger(monkeypatch):
    monkeypatch.setattr(run_ledger, "kind_group", lambda entity: "orcs")
    RunLedger.reset_run_state()
    RunLedger.configure(True, WATCH)
    yield
    RunLedger.reset_run_state()
    RunLedger.configure(False, None)


def _run(hungers, marks=None, results=None, alive=None, absent=()):
    """Feed one body's hunger by tick (tick 1 is the first); ``results`` maps a tick to that tick's intent results; ``absent`` lists ticks the body is missing from the state."""
    prior = _state(0, _entity(1, hungers[0]))
    for n, hunger in enumerate(hungers, start=1):
        current = _state(n) if n in absent else _state(n, _entity(1, hunger, alive=True if alive is None else alive(n), marks=marks))
        RunLedger._count_starving(prior, current, _update({1: (results or {}).get(n, [])}))
        prior = current


def _starving():
    return RunLedger.tally_event().payload["starving"]


def test_a_body_at_the_line_past_k_ticks_without_a_meal_is_flagged_with_what_it_tried():
    _run([100.0] * 6, marks={(0, 0): 0, (1, 0): 5}, results={2: [False], 3: [False, True]})
    s = _starving()
    assert s["stuck_count"] == 1 and s["longest_streak"] == {"orcs": 6} and s["starving_ticks"] == {"orcs": 6}
    example = s["stuck_examples"][0]
    assert example["entity_id"] == 1 and example["ticks"] == 6 and example["ended"] == "open"
    assert (example["transfers_accepted"], example["transfers_rejected"]) == (1, 2) and example["remembered_swept_cells"] == 1  # only the cell remembered since the run began (tick 1)


def test_a_run_of_exactly_k_ticks_is_not_flagged():
    _run([100.0] * K)
    assert _starving()["stuck_count"] == 0


def test_a_meal_ends_the_run_whatever_its_size_if_a_transfer_backs_it():
    _run([100.0, 100.0, 99.5, 100.0], results={3: [True]})
    s = _starving()
    assert s["meals"] == {"orcs": 1} and s["stuck_count"] == 0  # the run restarts at the meal tick: 2 ticks by tick 4, not more than K


def test_a_drop_without_a_transfer_is_a_meal_only_at_the_minimum_drop():
    _run([100.0, 99.5, 100.0, 100.0, 100.0, 100.0])
    assert _starving()["meals"] == {} and _starving()["stuck_count"] == 1
    RunLedger.reset_run_state()
    RunLedger.configure(True, WATCH)
    _run([100.0, 90.0, 100.0, 100.0, 100.0])
    assert _starving()["meals"] == {"orcs": 1}


def test_falling_below_the_line_ends_the_run_and_a_flagged_body_keeps_its_record():
    _run([100.0] * 5 + [80.0])
    s = _starving()
    assert s["stuck_count"] == 1 and s["stuck_examples"][0]["ended"] == "meal"  # the drop from 100 to 80 is a meal


def test_a_body_that_dies_stuck_is_recorded_as_died():
    _run([100.0] * 6, alive=lambda n: n < 6)
    assert _starving()["stuck_examples"][0]["ended"] == "died"


def test_no_watch_settings_means_no_section_and_no_counting():
    RunLedger.configure(True, None)
    _run([100.0] * 6)
    assert "starving" not in RunLedger.tally_event().payload


def test_reset_clears_every_counter():
    _run([100.0] * 6)
    RunLedger.reset_run_state()
    RunLedger.configure(True, WATCH)
    s = _starving()
    assert s["stuck_count"] == 0 and s["starving_ticks"] == {} and s["meals"] == {} and s["longest_streak"] == {}


def test_a_flagged_episode_is_not_rewritten_by_the_next_run():
    _run([100.0] * 6 + [98.5, 98.5, 98.5])  # a run of 6 (flagged), a small meal (drop 1.5), then a new run of 3 (not past K)
    s = _starving()
    assert s["stuck_count"] == 1 and len(s["stuck_examples"]) == 1
    example = s["stuck_examples"][0]
    assert (example["since"], example["ticks"], example["ended"]) == (1, 6, "meal")


def test_a_second_flagged_run_is_its_own_example_and_the_body_still_counts_once():
    _run([100.0] * 5 + [98.0] + [98.0] * 5)
    s = _starving()
    assert s["stuck_count"] == 1
    runs = sorted((e["since"], e["ticks"], e["ended"]) for e in s["stuck_examples"])
    assert runs == [(1, 5, "meal"), (6, 6, "open")]


def test_only_a_food_transfer_makes_a_tiny_drop_a_meal():
    _run([100.0, 100.0, 99.5, 100.0, 100.0, 100.0], results={3: [("SHOP_BUY", True)]})
    s = _starving()
    assert s["meals"] == {} and s["stuck_count"] == 1  # a purchase plus a 0.5 drop is not a meal
    assert s["stuck_examples"][0]["transfers_accepted"] == 0 and s["stuck_examples"][0]["transfers_rejected"] == 0  # and a non-food transfer is not something the body "tried"


def test_a_body_that_leaves_the_state_closes_its_run_as_gone_and_starts_fresh_when_it_returns():
    _run([100.0] * 8, absent=(5,))
    s = _starving()
    runs = sorted((e["since"], e["ended"]) for e in s["stuck_examples"])
    assert s["stuck_count"] == 1 and runs[0] == (1, "gone")  # run 1 (ticks 1-4, past K=3) closed when the body was absent; the return starts at tick 6


@pytest.mark.parametrize("raw, message", [
    (None, "expected a mapping"), ({"stuck_ticks": 0, "meal_min_drop": 1.0}, "stuck_ticks"), ({"stuck_ticks": 3, "meal_min_drop": 1.0}, "stuck_ticks"), ({"stuck_ticks": True, "meal_min_drop": 1.0}, "stuck_ticks"),
    ({"stuck_ticks": 1.5, "meal_min_drop": 1.0}, "stuck_ticks"), ({"stuck_ticks": 5}, "meal_min_drop"), ({"stuck_ticks": 5, "meal_min_drop": 0}, "meal_min_drop"),
    ({"stuck_ticks": 5, "meal_min_drop": "1"}, "meal_min_drop"),
    ({"stuck_ticks": 5, "meal_min_drop": float("nan")}, "meal_min_drop"), ({"stuck_ticks": 5, "meal_min_drop": float("inf")}, "meal_min_drop"),
])
def test_bad_settings_are_refused_with_the_source_named(raw, message):
    with pytest.raises(ValueError, match="src_name") as exc:
        parse_watch_settings(raw, "src_name")
    assert message in str(exc.value)


def test_the_real_settings_file_loads_and_a_missing_one_is_none(tmp_path):
    assert load_watch_settings() == WatchSettings(stuck_ticks=1500, meal_min_drop=1.0)
    assert load_watch_settings(tmp_path / "absent.yaml") is None
    broken = tmp_path / "broken.yaml"
    broken.write_text("stuck_ticks: [", encoding="utf-8")
    assert load_watch_settings(broken) is None


def test_reset_run_state_empties_every_mutable_class_attribute_of_the_ledger():
    """Written from the class's own attributes, so a field added without a reset fails here: every non-callable underscore attribute is set to a non-default value,
    reset_run_state() runs, and each must equal its clean value. ``_watch`` is configuration (set by ``configure``, not run state) and is the one exception."""
    RunLedger.reset_run_state()
    names = [n for n, v in vars(RunLedger).items() if n.startswith("_") and not n.startswith("__") and not callable(v) and not isinstance(v, (classmethod, staticmethod)) and n != "_watch"]
    assert "_streaks" in names and "_episodes" in names and "_stuck_bodies" in names and "_meals" in names  # the V9 fields are among them
    clean = {n: (type(getattr(RunLedger, n))() if isinstance(getattr(RunLedger, n), (dict, list, set)) else getattr(RunLedger, n)) for n in names}
    for n in names:
        v = getattr(RunLedger, n)
        setattr(RunLedger, n, {"x": 1} if isinstance(v, dict) else ["x"] if isinstance(v, list) else {1} if isinstance(v, set) else (not v) if isinstance(v, bool) else 12345)
    RunLedger.reset_run_state()
    stale = {n: getattr(RunLedger, n) for n in names if getattr(RunLedger, n) != clean[n]}
    assert not stale, f"reset_run_state() leaves run state behind: {sorted(stale)}"
