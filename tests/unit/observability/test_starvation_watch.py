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


def _update(**results):
    return SimpleNamespace(entity_updates={eid: SimpleNamespace(intent_results=[SimpleNamespace(accepted=a) for a in rs]) for eid, rs in results.items()})


@pytest.fixture(autouse=True)
def _ledger(monkeypatch):
    monkeypatch.setattr(run_ledger, "kind_group", lambda entity: "orcs")
    RunLedger.reset_run_state()
    RunLedger.configure(True, WATCH)
    yield
    RunLedger.reset_run_state()
    RunLedger.configure(False, None)


def _run(hungers, marks=None, results=None, alive=None):
    """Feed one body's hunger by tick (tick 1 is the first); ``results`` maps a tick to that tick's intent results."""
    prior = _state(0, _entity(1, hungers[0]))
    for n, hunger in enumerate(hungers, start=1):
        current = _state(n, _entity(1, hunger, alive=True if alive is None else alive(n), marks=marks))
        RunLedger._count_starving(prior, current, _update(**{1: (results or {}).get(n, [])}))
        prior = current


def _starving():
    return RunLedger.tally_event().payload["starving"]


def test_a_body_at_the_line_past_k_ticks_without_a_meal_is_flagged_with_what_it_tried():
    _run([100.0] * 6, marks={(0, 0): 0, (1, 0): 5}, results={2: [False], 3: [False, True]})
    s = _starving()
    assert s["stuck_count"] == 1 and s["longest_streak"] == {"orcs": 6} and s["starving_ticks"] == {"orcs": 6}
    example = s["stuck_examples"][0]
    assert example["entity_id"] == 1 and example["ticks"] == 6 and example["ended"] == "open"
    assert (example["transfers_accepted"], example["transfers_rejected"]) == (1, 2) and example["search_marks"] == 1  # only the mark made since the run began (tick 1)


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


@pytest.mark.parametrize("raw, message", [
    (None, "expected a mapping"), ({"stuck_ticks": 0, "meal_min_drop": 1.0}, "stuck_ticks"), ({"stuck_ticks": True, "meal_min_drop": 1.0}, "stuck_ticks"),
    ({"stuck_ticks": 1.5, "meal_min_drop": 1.0}, "stuck_ticks"), ({"stuck_ticks": 5}, "meal_min_drop"), ({"stuck_ticks": 5, "meal_min_drop": 0}, "meal_min_drop"),
    ({"stuck_ticks": 5, "meal_min_drop": "1"}, "meal_min_drop"),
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
